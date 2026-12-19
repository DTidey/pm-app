#!/bin/sh
# Development proxy start-up check (packet 066, DEC-51). PM_DEV_PUBLIC_ORIGIN is the one public
# origin of the development stack, https://<host>. PM_DEV_PUBLIC_HOST is its bare host name,
# because Compose cannot cut the scheme for the network alias. Set both or neither.
#
# The check writes /etc/nginx/conf.d/pm-dev-public.inc, which the server block includes:
# - neither set: an empty file, so the configuration is the same as before packet 066
# - both set and valid: `listen 443 ssl;` (inside the container only, for the issuer that the
#   API reaches through the network alias) and `server_name <host>;`. Round 2: with
#   PM_DEV_HTTPS_PORT=443 the template already listens on 443, so the file holds only the
#   server_name line. Nginx refuses a second `listen 443` in one server block.
# Round 3: the check also writes the proxy lines of `location /` (Vite) in pm-dev-vite.inc:
# - neither set: `include /etc/nginx/snippets/proxy.conf;`, the line of `location /` before
#   packet 066, and no map file
# - both set: the lines of snippets/proxy.conf with `Host $pm_vite_host`. The map file
#   pm-dev-public-map.conf (http level, through conf.d/*.conf) gives pm.localhost for the
#   public host and $host for every other host, so Vite still refuses an unknown host name.
# The host goes into the files only after the label rules below, so no Nginx syntax gets in.
set -eu

origin="${PM_DEV_PUBLIC_ORIGIN:-}"
host="${PM_DEV_PUBLIC_HOST:-}"
include=/etc/nginx/conf.d/pm-dev-public.inc
vite=/etc/nginx/conf.d/pm-dev-vite.inc
host_map=/etc/nginx/conf.d/pm-dev-public-map.conf

# A restart of the same container keeps conf.d, so remove the map of an earlier start first.
rm -f "$host_map"

fail() {
    echo "$0: $1" >&2
    echo "$0: Set PM_DEV_PUBLIC_ORIGIN=https://<host> and PM_DEV_PUBLIC_HOST=<host>, or neither." >&2
    exit 1
}

if [ -z "$origin" ] && [ -z "$host" ]; then
    : > "$include"
    echo "include /etc/nginx/snippets/proxy.conf;" > "$vite"
    exit 0
fi
[ -n "$origin" ] || fail "PM_DEV_PUBLIC_HOST is set, PM_DEV_PUBLIC_ORIGIN is not."
[ -n "$host" ] || fail "PM_DEV_PUBLIC_ORIGIN is set, PM_DEV_PUBLIC_HOST is not."

# A lower-case DNS name with at least one dot. No label starts or ends with "-".
case "$host" in
    *[!a-z0-9.-]* | .* | *. | *..* | -* | *- | *.-* | *-.*)
        fail "PM_DEV_PUBLIC_HOST must be a lower-case host name, for example demo.example.org."
        ;;
    localhost | *.localhost)
        fail "PM_DEV_PUBLIC_HOST must not be a localhost name."
        ;;
    *.*) ;;
    *)
        fail "PM_DEV_PUBLIC_HOST must be a full host name with a dot."
        ;;
esac
# The last label starts with a letter, so an IPv4 address is refused.
case "${host##*.}" in
    [a-z]*) ;;
    *) fail "PM_DEV_PUBLIC_HOST must be a host name, not an IP address." ;;
esac
for label in $(echo "$host" | tr '.' ' '); do
    [ "${#label}" -le 63 ] || fail "PM_DEV_PUBLIC_HOST has a label longer than 63 characters."
done
# Round 5: the DNS limit for the whole name.
[ "${#host}" -le 253 ] || fail "PM_DEV_PUBLIC_HOST is longer than 253 characters."
[ "$origin" = "https://$host" ] || fail "PM_DEV_PUBLIC_ORIGIN must be exactly https://$host."

# Round 5: the host goes into server_name and into the map as an anchored regex with escaped
# dots. Nginx puts plain names in hash tables with a default bucket of 64 bytes, so a long valid
# name stops `nginx -t` ("could not build map_hash"). Regex names use no hash table. The labels
# hold only a-z, 0-9 and "-", so the dot is the only character that needs an escape.
name="~^$(printf '%s' "$host" | sed 's/\./\\./g')\$"
# 05-pm-check-dev-port.sh runs first and has checked the port, so a plain comparison is safe.
if [ "${PM_DEV_HTTPS_PORT:-}" = 443 ]; then
    printf 'server_name %s;\n' "$name" > "$include"
else
    printf 'listen 443 ssl;\nserver_name %s;\n' "$name" > "$include"
fi
printf 'map $host $pm_vite_host {\n    default $host;\n    %s pm.localhost;\n}\n' "$name" > "$host_map"
# The lines of snippets/proxy.conf, with the Host of the map.
cat > "$vite" <<'EOF'
proxy_http_version 1.1;
proxy_set_header Host $pm_vite_host;
proxy_set_header X-Forwarded-For $remote_addr;
proxy_set_header X-Forwarded-Proto https;
error_log /dev/stderr crit;
EOF
