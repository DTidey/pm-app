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
# The host goes into the file only after the label rules below, so no Nginx syntax gets in.
set -eu

origin="${PM_DEV_PUBLIC_ORIGIN:-}"
host="${PM_DEV_PUBLIC_HOST:-}"
include=/etc/nginx/conf.d/pm-dev-public.inc

fail() {
    echo "$0: $1" >&2
    echo "$0: Set PM_DEV_PUBLIC_ORIGIN=https://<host> and PM_DEV_PUBLIC_HOST=<host>, or neither." >&2
    exit 1
}

if [ -z "$origin" ] && [ -z "$host" ]; then
    : > "$include"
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
[ "$origin" = "https://$host" ] || fail "PM_DEV_PUBLIC_ORIGIN must be exactly https://$host."

# 05-pm-check-dev-port.sh runs first and has checked the port, so a plain comparison is safe.
if [ "${PM_DEV_HTTPS_PORT:-}" = 443 ]; then
    printf 'server_name %s;\n' "$host" > "$include"
else
    printf 'listen 443 ssl;\nserver_name %s;\n' "$host" > "$include"
fi
