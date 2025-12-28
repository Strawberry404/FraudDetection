name := "FraudDetectionPipeline"

version := "1.0"

scalaVersion := "2.12.18"

libraryDependencies ++= Seq(
  "org.apache.spark" %% "spark-core" % "3.5.0",
  "org.apache.spark" %% "spark-sql" % "3.5.0",
  "org.apache.spark" %% "spark-mllib" % "3.5.0",
  "org.apache.spark" %% "spark-sql-kafka-0-10" % "3.5.0",
  "com.oracle.database.jdbc" % "ojdbc8" % "21.9.0.0",
  "mysql" % "mysql-connector-java" % "8.0.33"

)