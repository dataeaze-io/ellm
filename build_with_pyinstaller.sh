#!/bin/bash

# Find the full path to the .so file, then get its directory using dirname
PSYCOPG2_SO=$(find $(python -m pip show psycopg2-binary | grep Location | awk -F: '{print $2}' | xargs) -name "_psycopg*.so" | head -n 1)
PSYCOPG2_DIR=$(dirname "$PSYCOPG2_SO")

echo "Found psycopg2 binary: $PSYCOPG2_DIR"

pyinstaller complieaze-webapp.spec "$PSYCOPG2_SO"

