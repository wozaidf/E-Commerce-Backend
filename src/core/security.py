from argon2 import PasswordHasher

# PasswordHasher 默认使用 Argon2id，并自动生成随机盐。
password_hasher = PasswordHasher()
