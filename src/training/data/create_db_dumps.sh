#!/bin/sh

db_list=(
  "rbidb_1"
  "rbidb_2"
  "sebidb_1"
  "sebidb_2"
  "nfra"
  "irdai_1"
  "irdai_2"
)

db_host="complieaze-postgres.postgres.database.azure.com"
db_user="postgres"
db_port="5432"
db_password="Password123"

dump_dir="/data_sshd/data/complieaze_data/db_dumps"
mkdir -p "$dump_dir"
export PGPASSWORD="$db_password"

for db in "${db_list[@]}"; do
  echo "Creating dump for $db"
    time pg_dump -Fd -j 8 -h "$db_host" -U "$db_user" -p "$db_port" "$db" -f "$dump_dir/$db"
done