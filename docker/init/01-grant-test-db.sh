#!/bin/sh
set -eu

if [ -n "${MYSQL_USER:-}" ]; then
	mysql -uroot -p"${MYSQL_ROOT_PASSWORD}" -e "GRANT ALL PRIVILEGES ON \`test_%\`.* TO '${MYSQL_USER}'@'%'; FLUSH PRIVILEGES;"
fi
