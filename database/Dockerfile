FROM mysql:8.0

ENV MYSQL_ROOT_PASSWORD=root_password
ENV MYSQL_DATABASE=mydb
ENV MYSQL_USER=db_user
ENV MYSQL_PASSWORD=db_password

COPY schema.sql /docker-entrypoint-initdb.d/

# Remove tools the server does not need (both had critical vulnerabilities)
RUN rpm -e mysql-shell && rm -f /usr/local/bin/gosu

# Run as the unprivileged mysql user instead of root
USER mysql
