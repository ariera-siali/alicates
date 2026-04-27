#!/bin/bash

sleep 10

mongosh  --host mongo_db:27017 --eval<<EOF
var config = {
    "_id": "dbrs",
    "version": 1,
    "members": [
        {
            "_id": 1,
            "host": "mongo_db:27017",
            "priority": 3
        }
    ]
};
rs.initiate(config, { force: true });
rs.status();


var hashed_password = '\$2b\$12\$3GKmvLoasBq5vtwWLx5Cg.xT0Yame.GqcQERzWvyfZuB5eKciT24G'

echo: hashed_password

mongo --host mongo_db <<EOF
use RELY
db.users.insert({
    id_user: null,
    username: 'siali@sialitech.com',
    hashed_password: hashed_password,
    rol: 'admin',
    permissions: [],
    email_listing: [],
    first_name: 'Siali',
    last_name: 'Tech',
    company: 'Sialitech',
    job: 'Fabrica'
})
EOF