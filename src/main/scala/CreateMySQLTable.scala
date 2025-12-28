import java.sql.DriverManager

object CreateMySQLTable {
  def main(args: Array[String]): Unit = {
    println(">>> Creating MySQL database and table for fraud alerts...")

    // MySQL connection (connecting to MySQL server first)
    Class.forName("com.mysql.cj.jdbc.Driver")
    val connectionRoot = DriverManager.getConnection(
      "jdbc:mysql://localhost:3306/",
      "root",  // Default XAMPP MySQL user
      ""       // Default XAMPP MySQL password (empty)
    )

    val statementRoot = connectionRoot.createStatement()

    // Create database if not exists
    println(">>> Creating database 'fraud_detection'...")
    statementRoot.execute("CREATE DATABASE IF NOT EXISTS fraud_detection")
    println(">>> Database created/verified")

    statementRoot.close()
    connectionRoot.close()

    // Connect to the specific database
    val connection = DriverManager.getConnection(
      "jdbc:mysql://localhost:3306/fraud_detection",
      "root",
      ""
    )

    val statement = connection.createStatement()

    // Drop table if exists
    try {
      statement.execute("DROP TABLE IF EXISTS FRAUD_ALERTS")
      println(">>> Existing table dropped (if any)")
    } catch {
      case e: Exception => println(">>> No existing table to drop")
    }

    // Create table
    val createTableSQL = """
      CREATE TABLE FRAUD_ALERTS (
        alert_id INT AUTO_INCREMENT PRIMARY KEY,
        alert_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        step INT,
        trans_type VARCHAR(50),
        amount DECIMAL(18,2),
        name_orig VARCHAR(100),
        oldbalance_org DECIMAL(18,2),
        newbalance_orig DECIMAL(18,2),
        name_dest VARCHAR(100),
        oldbalance_dest DECIMAL(18,2),
        newbalance_dest DECIMAL(18,2),
        is_fraud INT,
        prediction_label VARCHAR(20),
        INDEX idx_timestamp (alert_timestamp),
        INDEX idx_amount (amount)
      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """

    statement.execute(createTableSQL)
    println(">>> FRAUD_ALERTS table created successfully!")

    // Verify table
    val rs = statement.executeQuery("SELECT COUNT(*) FROM FRAUD_ALERTS")
    if (rs.next()) {
      println(s">>> Table is ready (${rs.getInt(1)} records)")
    }

    // Show table structure
    println(">>> Table structure:")
    val rsDesc = statement.executeQuery("DESCRIBE FRAUD_ALERTS")
    while (rsDesc.next()) {
      println(s"    ${rsDesc.getString("Field")} - ${rsDesc.getString("Type")}")
    }

    rsDesc.close()
    rs.close()
    statement.close()
    connection.close()

    println(">>> MySQL DB setup complete!")
    println(">>> Database: fraud_detection")
    println(">>> Table: FRAUD_ALERTS")
  }
}