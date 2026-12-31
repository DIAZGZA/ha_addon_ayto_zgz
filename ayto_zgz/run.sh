#!/usr/bin/with-contenv bashio
# shellcheck shell=bash

export WEB_PORT="8099"
export BUS_POSTES="$(bashio::config 'bus_postes')"
export CACHE_SEGUNDOS="$(bashio::config 'cache_segundos')"

bashio::log.info "Ayto Zaragoza: panel web (ingress) en el puerto ${WEB_PORT}"
exec python3 /app/app.py
