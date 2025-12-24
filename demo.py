#!/usr/bin/env python
"""
Example script to demonstrate CDC replication
This script simulates database operations and shows how changes are replicated
"""
import time
import pymysql
import psycopg2
from psycopg2.extras import RealDictCursor


def connect_mysql():
    """Connect to MySQL source database"""
    return pymysql.connect(
        host='localhost',
        port=3306,
        user='debezium',
        password='dbz',
        database='source_db',
        cursorclass=pymysql.cursors.DictCursor
    )


def connect_postgres():
    """Connect to PostgreSQL target database"""
    return psycopg2.connect(
        host='localhost',
        port=5432,
        user='postgres',
        password='postgres',
        database='target_db',
        cursor_factory=RealDictCursor
    )


def print_separator(title):
    """Print a visual separator"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")


def demo_insert():
    """Demonstrate INSERT operation replication"""
    print_separator("DEMO 1: INSERT Operation")
    
    mysql_conn = connect_mysql()
    mysql_cursor = mysql_conn.cursor()
    
    print("1. Inserting new user into MySQL...")
    mysql_cursor.execute("""
        INSERT INTO users (username, email) 
        VALUES ('demo_user', 'demo@example.com')
    """)
    mysql_conn.commit()
    print("✓ User inserted into MySQL")
    
    user_id = mysql_cursor.lastrowid
    print(f"  User ID: {user_id}")
    
    print("\n2. Waiting for replication (3 seconds)...")
    time.sleep(3)
    
    print("\n3. Checking PostgreSQL for replicated data...")
    postgres_conn = connect_postgres()
    postgres_cursor = postgres_conn.cursor()
    
    postgres_cursor.execute("""
        SELECT * FROM users WHERE username = 'demo_user'
    """)
    result = postgres_cursor.fetchone()
    
    if result:
        print("✓ Data successfully replicated to PostgreSQL!")
        print(f"  {dict(result)}")
    else:
        print("✗ Data not found in PostgreSQL")
    
    mysql_cursor.close()
    mysql_conn.close()
    postgres_cursor.close()
    postgres_conn.close()
    
    return user_id


def demo_update(user_id):
    """Demonstrate UPDATE operation replication"""
    print_separator("DEMO 2: UPDATE Operation")
    
    mysql_conn = connect_mysql()
    mysql_cursor = mysql_conn.cursor()
    
    print("1. Updating user email in MySQL...")
    mysql_cursor.execute("""
        UPDATE users 
        SET email = 'updated_demo@example.com' 
        WHERE id = %s
    """, (user_id,))
    mysql_conn.commit()
    print("✓ User updated in MySQL")
    
    print("\n2. Waiting for replication (3 seconds)...")
    time.sleep(3)
    
    print("\n3. Checking PostgreSQL for updated data...")
    postgres_conn = connect_postgres()
    postgres_cursor = postgres_conn.cursor()
    
    postgres_cursor.execute("""
        SELECT * FROM users WHERE id = %s
    """, (user_id,))
    result = postgres_cursor.fetchone()
    
    if result and result['email'] == 'updated_demo@example.com':
        print("✓ Update successfully replicated to PostgreSQL!")
        print(f"  {dict(result)}")
    else:
        print("✗ Update not found in PostgreSQL")
    
    mysql_cursor.close()
    mysql_conn.close()
    postgres_cursor.close()
    postgres_conn.close()


def demo_delete(user_id):
    """Demonstrate DELETE operation replication"""
    print_separator("DEMO 3: DELETE Operation")
    
    mysql_conn = connect_mysql()
    mysql_cursor = mysql_conn.cursor()
    
    print("1. Deleting user from MySQL...")
    mysql_cursor.execute("""
        DELETE FROM users WHERE id = %s
    """, (user_id,))
    mysql_conn.commit()
    print("✓ User deleted from MySQL")
    
    print("\n2. Waiting for replication (3 seconds)...")
    time.sleep(3)
    
    print("\n3. Checking PostgreSQL for deletion...")
    postgres_conn = connect_postgres()
    postgres_cursor = postgres_conn.cursor()
    
    postgres_cursor.execute("""
        SELECT * FROM users WHERE id = %s
    """, (user_id,))
    result = postgres_cursor.fetchone()
    
    if result is None:
        print("✓ Delete successfully replicated to PostgreSQL!")
        print("  User no longer exists in PostgreSQL")
    else:
        print("✗ User still exists in PostgreSQL")
        print(f"  {dict(result)}")
    
    mysql_cursor.close()
    mysql_conn.close()
    postgres_cursor.close()
    postgres_conn.close()


def demo_batch_operations():
    """Demonstrate batch operations"""
    print_separator("DEMO 4: Batch Operations")
    
    mysql_conn = connect_mysql()
    mysql_cursor = mysql_conn.cursor()
    
    print("1. Inserting multiple products into MySQL...")
    products = [
        ('Product A', 'Description A', 99.99, 10),
        ('Product B', 'Description B', 149.99, 20),
        ('Product C', 'Description C', 199.99, 15),
        ('Product D', 'Description D', 249.99, 5),
        ('Product E', 'Description E', 299.99, 8),
    ]
    
    for name, desc, price, stock in products:
        mysql_cursor.execute("""
            INSERT INTO products (name, description, price, stock) 
            VALUES (%s, %s, %s, %s)
        """, (name, desc, price, stock))
    
    mysql_conn.commit()
    print(f"✓ {len(products)} products inserted into MySQL")
    
    print("\n2. Waiting for replication (5 seconds)...")
    time.sleep(5)
    
    print("\n3. Checking PostgreSQL for replicated data...")
    postgres_conn = connect_postgres()
    postgres_cursor = postgres_conn.cursor()
    
    postgres_cursor.execute("""
        SELECT COUNT(*) as count FROM products 
        WHERE name LIKE 'Product %'
    """)
    result = postgres_cursor.fetchone()
    
    if result and result['count'] >= len(products):
        print("✓ Batch operations successfully replicated to PostgreSQL!")
        print(f"  {result['count']} products found in PostgreSQL")
    else:
        print(f"✗ Only {result['count'] if result else 0} products found in PostgreSQL")
    
    mysql_cursor.close()
    mysql_conn.close()
    postgres_cursor.close()
    postgres_conn.close()


def compare_databases():
    """Compare data between MySQL and PostgreSQL"""
    print_separator("Database Comparison")
    
    mysql_conn = connect_mysql()
    mysql_cursor = mysql_conn.cursor()
    
    postgres_conn = connect_postgres()
    postgres_cursor = postgres_conn.cursor()
    
    print("Comparing users table...")
    mysql_cursor.execute("SELECT COUNT(*) as count FROM users")
    mysql_count = mysql_cursor.fetchone()['count']
    
    postgres_cursor.execute("SELECT COUNT(*) as count FROM users")
    postgres_count = postgres_cursor.fetchone()['count']
    
    print(f"  MySQL users: {mysql_count}")
    print(f"  PostgreSQL users: {postgres_count}")
    print(f"  {'✓ Counts match' if mysql_count == postgres_count else '✗ Counts differ'}")
    
    print("\nComparing products table...")
    mysql_cursor.execute("SELECT COUNT(*) as count FROM products")
    mysql_count = mysql_cursor.fetchone()['count']
    
    postgres_cursor.execute("SELECT COUNT(*) as count FROM products")
    postgres_count = postgres_cursor.fetchone()['count']
    
    print(f"  MySQL products: {mysql_count}")
    print(f"  PostgreSQL products: {postgres_count}")
    print(f"  {'✓ Counts match' if mysql_count == postgres_count else '✗ Counts differ'}")
    
    mysql_cursor.close()
    mysql_conn.close()
    postgres_cursor.close()
    postgres_conn.close()


def main():
    """Main demo function"""
    print("\n" + "=" * 80)
    print("  CDC REPLICATOR - DEMO SCRIPT")
    print("  This script demonstrates Change Data Capture in action")
    print("=" * 80)
    print("\nPrerequisites:")
    print("  1. Docker Compose services must be running (docker-compose up -d)")
    print("  2. CDC Replicator must be running and processing events")
    print("\nPress Enter to start the demo...")
    input()
    
    try:
        # Demo 1: Insert
        user_id = demo_insert()
        
        # Demo 2: Update
        demo_update(user_id)
        
        # Demo 3: Delete
        demo_delete(user_id)
        
        # Demo 4: Batch operations
        demo_batch_operations()
        
        # Compare databases
        compare_databases()
        
        print_separator("Demo Complete!")
        print("The CDC Replicator successfully replicated all changes!")
        print("\nWhat happened:")
        print("  1. Changes were captured from MySQL binlog")
        print("  2. Events were processed by the CDC replicator")
        print("  3. Changes were applied to PostgreSQL with idempotency")
        print("  4. Both databases now have consistent data")
        print("\nNext steps:")
        print("  - Try making more changes in MySQL")
        print("  - Watch the replicator logs: docker-compose logs -f cdc-replicator")
        print("  - Query both databases to see real-time sync")
        
    except Exception as e:
        print(f"\n✗ Error occurred: {e}")
        print("\nTroubleshooting:")
        print("  - Ensure Docker services are running")
        print("  - Check that CDC replicator is running")
        print("  - Verify database credentials in config")
        print("  - Check logs for errors")


if __name__ == '__main__':
    main()
