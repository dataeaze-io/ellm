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

db_host="localhost"
db_user="postgres"
db_port="5432"
db_password="hbSch##l"

dump_dir="/data_sshd/data/complieaze_data/db_dumps"
if [ ! -d "$dump_dir" ]; then
  echo " Dump directory does not exist, creating it at $dump_dir"
  echo "Cannot proceed without the dump directory. Exiting."
  exit 1
fi

export PGPASSWORD="$db_password"

for db in "${db_list[@]}"; do
  echo "Creating database $db"
    time pg_restore -Fd -C --clean -j 8 -h "$db_host" -U "$db_user" -p "$db_port" -d "postgres" "$dump_dir/$db"
done