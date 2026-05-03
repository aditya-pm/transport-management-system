import pymysql
from pymysql.cursors import DictCursor
import os

# You may override these with environment variables or change them here directly
DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
DB_USER = os.environ.get('DB_USER', 'root')
DB_PASSWORD = os.environ.get('DB_PASSWORD', '') # Empty password by default for XAMPP
DB_NAME = os.environ.get('DB_NAME', 'transport_management')

def get_connection(use_db=True):
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME if use_db else None,
            cursorclass=DictCursor,
            autocommit=True
        )
        return conn
    except pymysql.MySQLError as e:
        print(f"Error connecting to MySQL Database: {e}")
        return None

def init_db():
    # Connect without selecting database to create it first
    conn = get_connection(use_db=False)
    if not conn:
        print("Failed to initialize database. Is MySQL running?")
        return
        
    with conn.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME};")
    conn.close()

    # Now connect to the database and create tables
    conn = get_connection(use_db=True)
    with conn.cursor() as cursor:
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Vehicle (
            vehicle_id INT AUTO_INCREMENT PRIMARY KEY,
            registration_no VARCHAR(20) UNIQUE NOT NULL,
            model VARCHAR(50) NOT NULL,
            capacity INT NOT NULL CHECK (capacity > 0),
            status VARCHAR(20) DEFAULT 'Active'
        );
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Driver (
            driver_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            license_no VARCHAR(25) UNIQUE NOT NULL,
            phone VARCHAR(15) NOT NULL,
            experience INT
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Route (
            route_id INT AUTO_INCREMENT PRIMARY KEY,
            source VARCHAR(50) NOT NULL,
            destination VARCHAR(50) NOT NULL,
            distance DECIMAL(6,2)
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Schedule (
            schedule_id INT AUTO_INCREMENT PRIMARY KEY,
            route_id INT,
            vehicle_id INT,
            driver_id INT,
            departure_time DATETIME,
            arrival_time DATETIME,
            FOREIGN KEY (route_id) REFERENCES Route(route_id),
            FOREIGN KEY (vehicle_id) REFERENCES Vehicle(vehicle_id),
            FOREIGN KEY (driver_id) REFERENCES Driver(driver_id)
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Passenger (
            passenger_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            phone VARCHAR(15) UNIQUE,
            email VARCHAR(50) UNIQUE
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Booking (
            booking_id INT AUTO_INCREMENT PRIMARY KEY,
            passenger_id INT,
            schedule_id INT,
            seat_no INT NOT NULL,
            booking_date DATE,
            status VARCHAR(20) DEFAULT 'Booked' CHECK (status IN ('Booked','Paid')),
            FOREIGN KEY (passenger_id) REFERENCES Passenger(passenger_id),
            FOREIGN KEY (schedule_id) REFERENCES Schedule(schedule_id)
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Payment (
            payment_id INT AUTO_INCREMENT PRIMARY KEY,
            booking_id INT,
            amount DECIMAL(8,2),
            payment_mode VARCHAR(20),
            payment_date DATE,
            FOREIGN KEY (booking_id) REFERENCES Booking(booking_id)
        );
        ''')

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Maintenance (
            maintenance_id INT AUTO_INCREMENT PRIMARY KEY,
            vehicle_id INT,
            service_date DATE,
            cost DECIMAL(8,2),
            remarks VARCHAR(100),
            FOREIGN KEY (vehicle_id) REFERENCES Vehicle(vehicle_id)
        );
        ''')
        # 1. Create logging table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS booking_log(
            id INT AUTO_INCREMENT PRIMARY KEY,
            msg VARCHAR(100)
        );
        ''')

        # 2. Create Views
        cursor.execute("CREATE OR REPLACE VIEW passenger_view AS SELECT name, phone FROM Passenger;")
        cursor.execute("CREATE OR REPLACE VIEW booking_view AS SELECT booking_id, seat_no FROM Booking;")
        cursor.execute("""
        CREATE OR REPLACE VIEW combined_view AS 
        SELECT p.name, b.seat_no 
        FROM Passenger p JOIN Booking b ON p.passenger_id = b.passenger_id;
        """)

        # 3. Create Triggers
        cursor.execute("DROP TRIGGER IF EXISTS trig1;")
        cursor.execute("""
        CREATE TRIGGER trig1 AFTER INSERT ON Payment
        FOR EACH ROW
        BEGIN
            UPDATE Booking SET status='Paid' WHERE booking_id=NEW.booking_id;
        END;
        """)

        cursor.execute("DROP TRIGGER IF EXISTS trig2;")
        cursor.execute("""
        CREATE TRIGGER trig2 BEFORE INSERT ON Payment
        FOR EACH ROW
        BEGIN
            IF NEW.amount < 0 THEN SET NEW.amount = 0; END IF;
        END;
        """)

        cursor.execute("DROP TRIGGER IF EXISTS trig3;")
        cursor.execute("""
        CREATE TRIGGER trig3 AFTER INSERT ON Booking
        FOR EACH ROW
        BEGIN
            INSERT INTO booking_log(msg) VALUES ('New booking added');
        END;
        """)

        # 4. Create Stored Procedures (Cursors)
        cursor.execute("DROP PROCEDURE IF EXISTS cursor_passenger;")
        cursor.execute("""
        CREATE PROCEDURE cursor_passenger()
        BEGIN
            DECLARE done INT DEFAULT 0;
            DECLARE pname VARCHAR(50);
            DECLARE cur CURSOR FOR SELECT name FROM Passenger;
            DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;
            OPEN cur;
            read_loop: LOOP
                FETCH cur INTO pname;
                IF done THEN LEAVE read_loop; END IF;
                # Note: PyMySQL may not fetch simple SELECTs within loops gracefully
                SELECT pname;
            END LOOP;
            CLOSE cur;
        END;
        """)

        cursor.execute("DROP PROCEDURE IF EXISTS cursor_vehicle;")
        cursor.execute("""
        CREATE PROCEDURE cursor_vehicle()
        BEGIN
            DECLARE done INT DEFAULT 0;
            DECLARE vmodel VARCHAR(50);
            DECLARE cur CURSOR FOR SELECT model FROM Vehicle;
            DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;
            OPEN cur;
            read_loop: LOOP
                FETCH cur INTO vmodel;
                IF done THEN LEAVE read_loop; END IF;
                SELECT vmodel;
            END LOOP;
            CLOSE cur;
        END;
        """)

        cursor.execute("DROP PROCEDURE IF EXISTS cursor_driver;")
        cursor.execute("""
        CREATE PROCEDURE cursor_driver()
        BEGIN
            DECLARE done INT DEFAULT 0;
            DECLARE dname VARCHAR(50);
            DECLARE cur CURSOR FOR SELECT name FROM Driver;
            DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;
            OPEN cur;
            read_loop: LOOP
                FETCH cur INTO dname;
                IF done THEN LEAVE read_loop; END IF;
                SELECT dname;
            END LOOP;
            CLOSE cur;
        END;
        """)

    conn.close()
    print("Database initialization complete.")
