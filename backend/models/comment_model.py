from models.db import query_all, execute


def list_comments(user_id: int):
    sql = """
    SELECT c.*
    FROM comments c
    WHERE c.user_id = %s
    ORDER BY c.created_at DESC
    """
    return query_all(sql, (user_id,))


def create_comment(user_id: int, post_id: int, username: str, comment_text: str, platform: str, parent_comment_id=None):
    sql = """
    INSERT INTO comments (user_id, post_id, username, comment_text, platform, parent_comment_id)
    VALUES (%s, %s, %s, %s, %s, %s)
    """
    return execute(sql, (user_id, post_id, username, comment_text, platform, parent_comment_id))


def delete_comment(comment_id: int, user_id: int):
    sql = "DELETE FROM comments WHERE id = %s AND user_id = %s"
    execute(sql, (comment_id, user_id))

