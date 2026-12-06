#!/bin/bash
set -e # herhangi bir hata olursa scripti durdurur.
umask 077

sensor1_pass=$(openssl rand -hex 16)
sensor2_pass=$(openssl rand -hex 16)
collector_pass=$(openssl rand -hex 16)


echo "SENSOR1_PASS=$sensor1_pass" > .env
echo "SENSOR2_PASS=$sensor2_pass" >> .env
echo "COLLECTOR_PASS=$collector_pass" >> .env

MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd)/config/mosquitto:/mosquitto/config" eclipse-mosquitto:2.0.20 mosquitto_passwd -c -b /mosquitto/config/passwd  sensor1 "$sensor1_pass" 
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd)/config/mosquitto:/mosquitto/config" eclipse-mosquitto:2.0.20 mosquitto_passwd -b /mosquitto/config/passwd  sensor2 "$sensor2_pass" 
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd)/config/mosquitto:/mosquitto/config" eclipse-mosquitto:2.0.20 mosquitto_passwd -b /mosquitto/config/passwd  collector "$collector_pass" 