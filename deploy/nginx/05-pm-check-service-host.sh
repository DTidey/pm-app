#!/bin/sh
# Production proxy start-up check (packet 003). PM_SERVICE_HOST goes into server_name and into
# the CSP connect-src value, so it must be a plain lowercase host name with at least one dot.
set -eu

host="${PM_SERVICE_HOST:-}"
case "$host" in
    "" | *[!a-z0-9.-]* | .* | *. | *..* | -* | *-)
        echo "$0: PM_SERVICE_HOST must be the service host name, for example pm.example.org." >&2
        echo "$0: It is not set, or it is not a lowercase host name." >&2
        exit 1
        ;;
    *.*) ;;
    *)
        echo "$0: PM_SERVICE_HOST must be a full host name with a dot." >&2
        exit 1
        ;;
esac
