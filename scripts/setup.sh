#!/bin/bash

umask 077

sensor1_pass=$(openssl rand -hex 16)
sensor2_pass=$(openssl rand -hex 16)
collector_pass=$(openssl rand -hex 16)


echo "SENSOR1_PASS=$sensor1_pass" > .env
echo "SENSOR2_PASS=$sensor2_pass" >> .env
echo "COLLECTOR_PASS=$collector_pass" >> .env