#!/bin/sh
mkdir -p ref
curl -sL -o ref/pg10.txt https://www.gutenberg.org/cache/epub/10/pg10.txt
curl -sL -o ref/pip-26.2.2.pyz https://bootstrap.pypa.io/pip/zipapp/pip-26.2.2.pyz
sha256sum ref/*
