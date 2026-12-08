#!/bin/sh
set -eu

usage() {
    printf '%s\n' \
        'Usage: install.sh [install|update|uninstall|status|rollback] [installer options]' \
        'Default action is install. Use -h or --help for this help.'
}

cleanup() {
    status=$?
    trap - 0
    trap '' HUP INT TERM
    if [ -n "${work_dir:-}" ]; then
        if ! rm -rf "$work_dir"; then
            printf 'Unable to remove temporary directory: %s\n' "$work_dir" >&2
            if [ "$status" -eq 0 ]; then
                status=1
            fi
        fi
    fi
    exit "$status"
}

install_embercache() {
    action=install
    if [ "$#" -gt 0 ]; then
        case "$1" in
            -h|--help)
                usage
                return 0
                ;;
            install|update|uninstall|status|rollback)
                action=$1
                shift
                ;;
            *)
                usage >&2
                return 2
                ;;
        esac
    fi

    if [ "$action" = update ]; then
        action=install
    fi

    missing=
    for tool in curl tar mktemp python3; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            missing="$missing $tool"
        fi
    done
    if [ -n "$missing" ]; then
        printf 'Missing required commands:%s\n' "$missing" >&2
        return 1
    fi
    if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
        printf 'Python 3.10 or newer is required.\n' >&2
        return 1
    fi

    tmp_root=${TMPDIR:-/tmp}
    case "$tmp_root" in
        /*) ;;
        *) tmp_root=$(CDPATH= cd "./$tmp_root" && pwd -P) ;;
    esac

    work_dir=
    trap cleanup 0
    trap 'exit 129' HUP
    trap 'exit 130' INT
    trap 'exit 143' TERM
    work_dir=$(mktemp -d "$tmp_root/embercache-install.XXXXXXXX")
    archive=$work_dir/archive.tar.gz
    source_dir=$work_dir/source
    mkdir "$source_dir"

    curl -fsSL -o "$archive" 'https://github.com/Geeboh/embercache/archive/refs/heads/main.tar.gz'
    tar -xzf "$archive" --strip-components=1 -C "$source_dir"
    if [ ! -f "$source_dir/install.py" ]; then
        printf 'Downloaded archive does not contain install.py.\n' >&2
        return 1
    fi
    python3 "$source_dir/install.py" "$action" "$@"
}

install_embercache "$@"
