from models.db import query_all, query_one, execute


def list_posts(user_id: int):
    sql = """
    SELECT p.*
    FROM posts p
    WHERE p.user_id = %s
    ORDER BY p.created_at DESC
    """
    return query_all(sql, (user_id,))


def get_post(post_id: int, user_id: int):
    sql = "SELECT * FROM posts WHERE id = %s AND user_id = %s"
    return query_one(sql, (post_id, user_id))


def create_post(user_id: int, title: str, content: str, platform: str, scheduled_at=None):
    sql = """
    INSERT INTO posts (user_id, title, content, platform, scheduled_at)
    VALUES (%s, %s, %s, %s, %s)
    """
    return execute(sql, (user_id, title, content, platform, scheduled_at))


def update_post(post_id: int, user_id: int, title: str, content: str, platform: str, scheduled_at=None):
    sql = """
    UPDATE posts
    SET title = %s,
        content = %s,
        platform = %s,
        scheduled_at = %s
    WHERE id = %s AND user_id = %s
    """
    execute(sql, (title, content, platform, scheduled_at, post_id, user_id))


def delete_post(post_id: int, user_id: int):
    sql = "DELETE FROM posts WHERE id = %s AND user_id = %s"
    execute(sql, (post_id, user_id))

