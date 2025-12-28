import org.apache.spark.sql.SparkSession
import org.apache.spark.ml.feature.{StringIndexer, VectorAssembler}
import org.apache.spark.ml.classification.RandomForestClassifier
import org.apache.spark.ml.{Pipeline, PipelineModel}
import org.apache.spark.ml.evaluation.MulticlassClassificationEvaluator
import org.apache.spark.sql.types._

object ModelTrainer {
  def main(args: Array[String]): Unit = {
    val spark = SparkSession.builder()
      .appName("FraudModelTrainer")
      .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")
    println(">>> Reading training CSV file...")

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

    val data = spark.read
      .option("header", "true")
      .schema(schema)
      .csv("/opt/spark/work-dir/src/main/scala/Fraud_Training.csv")

    println(s">>> Training data loaded: ${data.count()} records")

    println(">>> Fraud distribution:")
    data.groupBy("isFraud").count().show()

    val indexer = new StringIndexer()
      .setInputCol("type")
      .setOutputCol("typeIndex")
      .setHandleInvalid("keep")

    val assembler = new VectorAssembler()
      .setInputCols(Array("typeIndex", "amount", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"))
      .setOutputCol("features")
      .setHandleInvalid("keep")

    val rf = new RandomForestClassifier()
      .setLabelCol("isFraud")
      .setFeaturesCol("features")
      .setNumTrees(50)
      .setMaxDepth(10)

    val pipeline = new Pipeline().setStages(Array(indexer, assembler, rf))

    println(">>> Splitting data (80% Train, 20% Validation)...")
    val Array(trainingData, testData) = data.randomSplit(Array(0.8, 0.2), seed = 42)

    println(">>> Training the model (this may take a few minutes)...")
    val model = pipeline.fit(trainingData)

    println(">>> Evaluating the model...")
    val predictions = model.transform(testData)

    val evaluator = new MulticlassClassificationEvaluator()
      .setLabelCol("isFraud")
      .setPredictionCol("prediction")
      .setMetricName("accuracy")

    val accuracy = evaluator.evaluate(predictions)
    println(s"Model Accuracy: ${(accuracy * 100).round}%")

    println(">>> Confusion Matrix:")
    predictions.groupBy("isFraud", "prediction").count().show()

    println(">>> Saving the model...")
    model.write.overwrite().save("/opt/spark/work-dir/fraud-model")

    println(">>> Training complete! Model saved to /opt/spark/work-dir/fraud-model")
    spark.stop()
  }
}