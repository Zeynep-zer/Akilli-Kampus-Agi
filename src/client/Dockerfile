# Test istemcisi (client1 / client2) - Kişi 1
# curl     : HTTP/HTTPS testleri (curl --cacert /certs/root.crt ...)
# bind-tools: dig (DNS testleri)
# iproute2 : ip addr / ip route
# iputils  : ping
# python3  : kesinti ve HTTP ölçüm betikleri (Kişi 2, Kişi 4) bu istemcide çalışır
FROM python:3.12.7-alpine@sha256:5049c050bdc68575a10bcb1885baa0689b6c15152d8a56a7e399fb49f783bf98
RUN apk add --no-cache curl bind-tools iproute2 iputils
CMD ["sleep", "infinity"]
