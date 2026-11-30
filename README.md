# CitySupply Wholesale — Data Pipeline & Baseline Metrics

## Project Overview
This project focuses on analysing CitySupply's operational delivery performance using Python and Pandas. The objective is to build a repeatable data pipeline, validate the available datasets, and calculate baseline business metrics.

## Datasets
Three datasets are used:
- `da_bus_routes.csv` — Bus route information.
- `da_journey_records.csv` — Journey and delivery records.
- `da_ridership_summary.csv` — Monthly supplier summary.

## Tools Used
- Python
- Pandas
- NumPy
- Matplotlib
- Google Colab
- Git and GitHub

## Analysis Performed
- Dataset inspection and data-quality checks.
- Route ID validation and supplier coverage checks.
- Overall baseline KPI calculations.
- Supplier-wise performance analysis.
- Monthly OTIF trend analysis.
- Route-wise performance analysis.

## Key Baseline Results
- Total journey records: 110
- OTIF rate: 70%
- On-time delivery rate: 70.91%
- In-full delivery rate: 77.27%
- Quantity fulfilment: 99.46%
- Average lead time: 1.91 days

## Outputs
The pipeline generates baseline metrics, supplier performance, monthly performance and route-wise performance reports.

## Execution
Run the pipeline from the project root:

```bash
python run_pipeline.py
```

Ensure the three source CSV files are placed inside the `data/` directory before execution.
