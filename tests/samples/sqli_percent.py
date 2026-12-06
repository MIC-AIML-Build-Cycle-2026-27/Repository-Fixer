def find_order(cursor, order_id):
    query = "SELECT * FROM orders WHERE id = %s" % order_id
    cursor.execute(query)
    return cursor.fetchall()
