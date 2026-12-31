# Databricks notebook source
# MAGIC %md
# MAGIC # Phase 1 — Electronics Lakehouse (Track ODD)
# MAGIC Student allocation: D0 = 1. Source: Rabie El Kharoua, *Predict Consumer Electronics Sales Dataset*, Kaggle v1, CC BY 4.0. This is a synthetic educational dataset; derived dates, narratives and price changes below are explicitly generated, not original observations.
# MAGIC
# MAGIC **1.1** Bronze/Silver/Gold · **1.2** Atomic Delta MERGE SCD Type 2 · **1.3** RDD vs DataFrame execution.

# COMMAND ----------

# 1.1 — ADLS connection (no credential is embedded in this notebook)
from pyspark.sql import functions as F, types as T
from delta.tables import DeltaTable
from datetime import datetime
from time import perf_counter
from statistics import median

ACCOUNT = 'stbdcw2'
HOST = f'{ACCOUNT}.dfs.core.windows.net'
FILE = 'consumer_electronics_sales_data.csv'
SOURCE_URL = 'https://www.kaggle.com/datasets/rabieelkharoua/consumer-electronics-sales-dataset'
BRONZE = f'abfss://bronze@{HOST}'
SILVER = f'abfss://silver@{HOST}'
GOLD = f'abfss://gold@{HOST}'
RAW_PATH = f'{BRONZE}/{FILE}'
BRONZE_DELTA = f'{BRONZE}/electronics_delta'
SILVER_DELTA = f'{SILVER}/electronics_delta'
GOLD_DELTA = f'{GOLD}/electronics_summary_delta'
DIM_PATH = f'{GOLD}/dim_product_state_electronics'

spark.conf.set(f'fs.azure.account.key.{HOST}', dbutils.secrets.get(scope='bdcw-phase1', key='adls-key'))
spark.conf.set('spark.sql.session.timeZone', 'UTC')
spark.conf.set('spark.sql.shuffle.partitions', '8')
print('ADLS bronze contents:')
for item in dbutils.fs.ls(BRONZE):
    print(item.name, item.size)

# COMMAND ----------

# 1.1 — Bronze: keep original CSV untouched; all source values remain native columns.
NATIVE = ['ProductID','ProductCategory','ProductBrand','ProductPrice','CustomerAge',
          'CustomerGender','PurchaseFrequency','CustomerSatisfaction','PurchaseIntent']
raw = spark.read.option('header', True).option('mode', 'FAILFAST').csv(RAW_PATH)
assert raw.columns == NATIVE, f'Unexpected source schema: {raw.columns}'
bronze = (raw.withColumn('ingest_timestamp', F.current_timestamp())
          .withColumn('source_file', F.lit(FILE))
          .withColumn('source_provenance', F.lit(SOURCE_URL))
          .withColumn('source_version', F.lit('Kaggle v1 / CC BY 4.0')))
bronze.write.format('delta').mode('overwrite').save(BRONZE_DELTA)
bronze = spark.read.format('delta').load(BRONZE_DELTA)
bronze_count = bronze.count()
print('BRONZE DELTA:', BRONZE_DELTA)
print('Bronze records:', bronze_count, '| Native columns:', len(NATIVE))
bronze.printSchema()
display(bronze.limit(8))

# COMMAND ----------

# 1.1 — Silver: typed native fields + required derived contract.
# ProductID is unique in the downloaded version; using it and file name gives stable record ids.
typed = bronze.withColumn('ProductID', F.trim('ProductID'))
for name in ['ProductPrice']:
    typed = typed.withColumn(name, F.expr(f'try_cast({name} AS DOUBLE)'))
for name in ['CustomerAge','CustomerGender','PurchaseFrequency','CustomerSatisfaction','PurchaseIntent']:
    typed = typed.withColumn(name, F.expr(f'try_cast({name} AS INT)'))
for name in ['ProductCategory','ProductBrand']:
    typed = typed.withColumn(name, F.trim(name))
valid = (F.col('ProductID').isNotNull() & (F.length('ProductID') > 0)
         & F.expr('try_cast(ProductID AS BIGINT)').isNotNull()
         & (F.length('ProductCategory') > 0) & (F.length('ProductBrand') > 0)
         & F.col('ProductPrice').isNotNull() & ~F.isnan('ProductPrice') & (F.col('ProductPrice') >= 0)
         & F.col('CustomerAge').isNotNull() & F.col('CustomerGender').isin(0,1)
         & (F.col('PurchaseFrequency') >= 0) & F.col('CustomerSatisfaction').between(1,5)
         & F.col('PurchaseIntent').isin(0,1))
valid = F.coalesce(valid, F.lit(False))
rejected_count = typed.filter(~valid).count()
clean = typed.filter(valid)
clean_count = clean.count()
assert clean.select('ProductID').distinct().count() == clean_count, 'Source product identifiers must be unique for this version.'
min_id = clean.select(F.min(F.col('ProductID').cast('long'))).first()[0]
silver = (clean.withColumn('record_id', F.sha2(F.concat_ws('|', 'source_file', 'ProductID'), 256))
          .withColumn('product_id', F.col('ProductID').cast('string'))
          .withColumn('category', F.col('ProductCategory'))
          .withColumn('primary_metric', F.col('ProductPrice').cast('double'))
          .withColumn('secondary_metric', F.col('CustomerSatisfaction').cast('double'))
          .withColumn('target_label', F.col('PurchaseIntent').cast('int'))
          .withColumn('event_timestamp', F.expr(f'timestamp_seconds(1704067200 + (cast(ProductID as bigint) - {min_id}) * 60)'))
          .withColumn('event_timestamp_origin', F.lit('generated: 2024-01-01 UTC plus 60s per ordered ProductID'))
          .withColumn('summary_context', F.concat(F.lit('Generated summary: '), F.col('ProductBrand'), F.lit(' '), F.col('category'), F.lit(' priced USD '), F.round('primary_metric',2).cast('string'), F.lit('; satisfaction '), F.col('CustomerSatisfaction').cast('string'), F.lit('/5.')))
          .withColumn('scd_value', F.col('ProductPrice').cast('double')))
assert silver.select('record_id').distinct().count() == clean_count
silver.write.format('delta').mode('overwrite').partitionBy('category').save(SILVER_DELTA)
silver = spark.read.format('delta').load(SILVER_DELTA)
print('SILVER DELTA:', SILVER_DELTA)
print('Bronze:', bronze_count, '| Rejected:', rejected_count, '| Silver:', silver.count(), '| Unique record IDs:', silver.select('record_id').distinct().count())
silver.printSchema()
display(silver.select('record_id','product_id','category','primary_metric','secondary_metric','target_label','event_timestamp','summary_context','scd_value').limit(8))
display(silver.groupBy('category').count().orderBy('category'))

# COMMAND ----------

# 1.1 — Gold: product/category operational summaries.
gold = (silver.groupBy('category','product_id')
        .agg(F.count('*').alias('record_count'),
             F.avg('primary_metric').alias('avg_price_usd'),
             F.avg('secondary_metric').alias('avg_satisfaction_1_to_5'),
             F.avg('target_label').alias('positive_purchase_intent_rate')))
gold.write.format('delta').mode('overwrite').save(GOLD_DELTA)
gold = spark.read.format('delta').load(GOLD_DELTA)
print('GOLD DELTA:', GOLD_DELTA)
print('Gold groups:', gold.count(), '| Total source records represented:', gold.agg(F.sum('record_count')).first()[0])
print('Units: price USD, satisfaction rating 1–5, positive intent fraction 0–1.')
assert gold.agg(F.sum('record_count')).first()[0] == clean_count
display(gold.orderBy('category','product_id').limit(10))
print('Delta Silver partitions:', [x.name for x in dbutils.fs.ls(SILVER_DELTA)])

# COMMAND ----------

# 1.2 — Initialise the historical dimension from unmodified Silver prices.
# Validity intervals are [valid_from, valid_to). The dates are synthetic and deterministic.
base_ts = F.to_timestamp(F.lit('2024-01-01 00:00:00'))
base = silver.select('product_id','category','scd_value').withColumn('valid_from', base_ts) \
    .withColumn('valid_to', F.lit(None).cast('timestamp')).withColumn('is_current', F.lit(True)) \
    .withColumn('value_origin', F.lit('native Kaggle price'))
base.write.format('delta').mode('overwrite').save(DIM_PATH)
print('SCD2 BEFORE:', base.count(), 'current rows')
changes = (base.orderBy(F.col('product_id').cast('long')).limit(500)
           .select('product_id','category',
                   (F.round(F.col('scd_value')*1.05,2)+F.lit(0.01)).alias('scd_value'))
           .withColumn('change_time', F.expr(f'timestamp_seconds(1706745600 + (cast(product_id as bigint)-{min_id}) * 60)'))
           .withColumn('value_origin', F.lit('synthetic test: price +5%, rounded + USD 0.01')))
changed_count = changes.count()
sample_ids = [r.product_id for r in changes.orderBy(F.col('product_id').cast('long')).limit(5).collect()]
display(base.filter(F.col('product_id').isin(sample_ids)).orderBy('product_id'))
print('Deterministic synthetic change batch:', changed_count)
display(changes.orderBy(F.col('product_id').cast('long')).limit(5))

# COMMAND ----------

# 1.2 — ONE atomic Delta MERGE: match row expires; null merge key inserts replacement.
dim = DeltaTable.forPath(spark, DIM_PATH)
current = dim.toDF().filter('is_current').select('product_id','scd_value')
actual_changes = changes.alias('s').join(current.alias('t'), 'product_id') \
    .filter(F.col('s.scd_value') != F.col('t.scd_value')).select('s.*')
staged = (actual_changes.withColumn('merge_key', F.col('product_id'))
          .unionByName(actual_changes.withColumn('merge_key', F.lit(None).cast('string'))))
(dim.alias('t').merge(staged.alias('s'), 't.product_id = s.merge_key AND t.is_current = true')
 .whenMatchedUpdate(condition='t.scd_value <> s.scd_value',
                    set={'is_current':'false','valid_to':'s.change_time'})
 .whenNotMatchedInsert(values={'product_id':'s.product_id','category':'s.category','scd_value':'s.scd_value',
                              'valid_from':'s.change_time','valid_to':'CAST(NULL AS TIMESTAMP)',
                              'is_current':'true','value_origin':'s.value_origin'})
 .execute())
results = dim.toDF()
active = results.filter('is_current').count()
closed = results.filter('NOT is_current').count()
assert active == clean_count and closed == changed_count
assert results.count() == clean_count + changed_count
assert results.filter('is_current').groupBy('product_id').count().filter('count <> 1').count() == 0
assert results.filter('(is_current AND valid_to IS NOT NULL) OR (NOT is_current AND (valid_to IS NULL OR valid_to <= valid_from))').count() == 0
print('SCD2 AFTER: total=', results.count(), '| active=', active, '| closed=', closed)
print('PASS: one current version per product and valid closed intervals.')
display(results.filter(F.col('product_id').isin(sample_ids)).orderBy('product_id','valid_from'))
display(dim.history(3).select('version','operation','operationMetrics'))

# COMMAND ----------

# 1.3 — Identical low-outcome group counts, RDD and Catalyst DataFrame.
# Shared projection/cache gives both approaches the same already-read input.
work = silver.select('category','ProductBrand','CustomerSatisfaction').cache()
print('Benchmark input rows:', work.count(), '| Filter: CustomerSatisfaction <= 2')
sc = spark.sparkContext
rdd = (work.rdd.filter(lambda r: r.CustomerSatisfaction <= 2)
       .map(lambda r: ((r.category, r.ProductBrand), 1)).reduceByKey(lambda a,b: a+b))
df_result = work.filter(F.col('CustomerSatisfaction') <= 2).groupBy('category','ProductBrand').count()
print('RDD LINEAGE:')
lineage = rdd.toDebugString()
print(lineage.decode() if isinstance(lineage, bytes) else lineage)
print('DATAFRAME EXTENDED PLAN:')
df_result.explain(extended=True)
# Warm both approaches before taking three measurements each; no production-scale claim.
rdd.collect(); df_result.collect()
rdd_times, df_times = [], []
for i in range(3):
    sc.setJobGroup(f'phase1-rdd-{i+1}', f'Phase 1.3 RDD benchmark {i+1}')
    start = perf_counter(); r_rows = dict(rdd.collect()); rdd_times.append(perf_counter()-start)
    sc.setJobGroup(f'phase1-dataframe-{i+1}', f'Phase 1.3 DataFrame benchmark {i+1}')
    start = perf_counter(); d_rows = {(r.category,r.ProductBrand):r['count'] for r in df_result.collect()}; df_times.append(perf_counter()-start)
# sc.clearJobGroup()
assert r_rows == d_rows
print('PASS: RDD and DataFrame returned identical group counts.')
print('Low-outcome rows:', sum(r_rows.values()), '| Groups:', len(r_rows))
print('RDD seconds:', [round(x,4) for x in rdd_times], '| median:', round(median(rdd_times),4))
print('DataFrame seconds:', [round(x,4) for x in df_times], '| median:', round(median(df_times),4))
display(df_result.orderBy('category','ProductBrand'))
work.unpersist()
