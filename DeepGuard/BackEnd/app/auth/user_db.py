users_db = {}

def add_user(username, hashed_pw):
    users_db[username] = {"username": username, "hashed_password": hashed_pw}

def get_user(username):
    return users_db.get(username)