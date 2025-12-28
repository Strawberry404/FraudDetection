import org.apache.spark.sql.{DataFrame, SparkSession}
import org.apache.spark.sql.functions._
import org.apache.spark.sql.types._
import org.apache.spark.ml.PipelineModel
import org.apache.spark.sql.streaming.Trigger

import java.util.Properties

object FraudDetectionStreaming {
  def main(args: Array[String]): Unit = {
    val spark = SparkSession.builder()
      .appName("FraudDetectionStreaming")
      .master("local[*]")
      .config("spark.sql.streaming.checkpointLocation", "/opt/spark/work-dir/checkpoint")
      .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")

    println(">>> Loading trained model...")
    val model = PipelineModel.load("/opt/spark/work-dir/fraud-model")
    println(">>> Model loaded successfully!")

    val schema = new StructType()
      .add("step", IntegerType)
      .add("type", StringType)
      .add("amount", DoubleType)
      .add("nameOrig", StringType)
      .add("oldbalanceOrg", DoubleType)
      .add("newbalanceOrig", DoubleType)
      .add("nameDest", StringType)
      .add("oldbalanceDest", DoubleType)
      .add("newbalanceDest", DoubleType)
      .add("isFraud", IntegerType)
      .add("isFlaggedFraud", IntegerType)

    println(">>> Connecting to Kafka...")
    val kafkaDF = spark.readStream
      .format("kafka")
      .option("kafka.bootstrap.servers", "kafka:29092")
      .option("subscribe", "fraud_transactions_kafka")
      .option("startingOffsets", "earliest")
      .load()

    val parsedDF = kafkaDF
      .selectExpr("CAST(value AS STRING) as csv")
      .select(from_csv(col("csv"), schema, Map.empty[String, String]).as("data"))
      .select("data.*")
      .withColumn("timestamp", current_timestamp())

    println(">>> Applying ML model for predictions...")
    val predictionsDF = model.transform(parsedDF)
      .withColumn("predictionLabel",
        when(col("prediction") === 1.0, "FRAUD").otherwise("LEGITIMATE"))

    // MySQL connection properties
    val mysqlProps = new Properties()
    mysqlProps.put("user", "root")
    mysqlProps.put("password", "")
    mysqlProps.put("driver", "com.mysql.cj.jdbc.Driver")
    val mysqlUrl = "jdbc:mysql://host.docker.internal:3306/fraud_detection"

    // Write ALL transactions to Data Lake (Parquet)
    println(">>> Starting Data Lake writer (all transactions)...")
    val dataLakeWriter = predictionsDF
      .select("timestamp", "step", "type", "amount", "nameOrig", "oldbalanceOrg",
        "newbalanceOrig", "nameDest", "oldbalanceDest", "newbalanceDest",
        "isFraud", "prediction", "predictionLabel")
      .writeStream
      .format("parquet")
      .option("path", "/opt/spark/work-dir/data-lake")
      .option("checkpointLocation", "/opt/spark/work-dir/checkpoint/datalake")
      .outputMode("append")
      .trigger(Trigger.ProcessingTime("10 seconds"))
      .start()

    // Write ONLY FRAUD to MySQL DB
    println(">>> Starting MySQL DB writer (fraud alerts only)...")
    val fraudWriter = predictionsDF
      .filter(col("prediction") === 1.0)
      .select(
        col("timestamp").as("alert_timestamp"),
        col("step").as("step"),
        col("type").as("trans_type"),
        col("amount").as("amount"),
        col("nameOrig").as("name_orig"),
        col("oldbalanceOrg").as("oldbalance_org"),
        col("newbalanceOrig").as("newbalance_orig"),
        col("nameDest").as("name_dest"),
        col("oldbalanceDest").as("oldbalance_dest"),
        col("newbalanceDest").as("newbalance_dest"),
        col("isFraud").as("is_fraud"),
        col("predictionLabel").as("prediction_label")
      )
      .writeStream
      .foreachBatch { (batchDF:DataFrame, batchId:Long) =>
        if (!batchDF.isEmpty) {
          println(s">>> FRAUD ALERT! Writing ${batchDF.count()} fraud transactions to MySQL DB...")
          batchDF.write
            .mode("append")
            .jdbc(mysqlUrl, "FRAUD_ALERTS", mysqlProps)
        }
      }
      .option("checkpointLocation", "/opt/spark/work-dir/checkpoint/mysql")
      .trigger(Trigger.ProcessingTime("5 seconds"))
      .start()

    // Console output for monitoring
    val consoleWriter = predictionsDF
      .groupBy("predictionLabel")
      .count()
      .writeStream
      .format("console")
      .outputMode("complete")
      .trigger(Trigger.ProcessingTime("10 seconds"))
      .start()

    println(">>> Fraud Detection System is RUNNING!")
    println(">>> Monitoring:")
    println("    - All transactions → /opt/spark/work-dir/data-lake (Parquet)")
    println("    - Fraud alerts → MySQL DB (FRAUD_ALERTS table)")
    println(">>> Press Ctrl+C to stop")

    spark.streams.awaitAnyTermination()
  }
}