import java.sql.DriverManager

object CreateOracleTable {
  def main(args: Array[String]): Unit = {
    println(">>> Creating Oracle DB table for fraud alerts...")

    Class.forName("oracle.jdbc.driver.OracleDriver")
    val connection = DriverManager.getConnection(
      "jdbc:oracle:thin:@localhost:1521:XE",
      "SYSTEM",
      "oracle"
    )

    val statement = connection.createStatement()

    try {
      statement.execute("DROP TABLE FRAUD_ALERTS")
      println(">>> Existing table dropped")
    } catch {
      case e: Exception => println(">>> No existing table to drop")
    }

    val createTableSQL = """
      CREATE TABLE FRAUD_ALERTS (
        ALERT_ID NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        ALERT_TIMESTAMP TIMESTAMP,
        STEP NUMBER,
        TRANS_TYPE VARCHAR2(50),
        AMOUNT NUMBER(18,2),
        NAME_ORIG VARCHAR2(100),
        OLDBALANCE_ORG NUMBER(18,2),
        NEWBALANCE_ORIG NUMBER(18,2),
        NAME_DEST VARCHAR2(100),
        OLDBALANCE_DEST NUMBER(18,2),
        NEWBALANCE_DEST NUMBER(18,2),
        IS_FRAUD NUMBER(1),
        PREDICTION_LABEL VARCHAR2(20)
      );
    """

    statement.execute(createTableSQL)
    println(">>> FRAUD_ALERTS table created successfully!")

    val rs = statement.executeQuery("SELECT COUNT(*) FROM FRAUD_ALERTS")
    if (rs.next()) {
      println(s">>> Table is ready (${rs.getInt(1)} records)")
    }

    rs.close()
    statement.close()
    connection.close()

    println(">>> Oracle DB setup complete!")
  }
}