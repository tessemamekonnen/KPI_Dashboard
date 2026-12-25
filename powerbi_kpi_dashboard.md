# Supermarket KPI dashboard in Power BI

## 1. Load the data

Home > Get data > Blank query > Advanced Editor. Paste this, change the file path, and name the query `Sales`.

```powerquery
let
    Source = Parquet.Document(File.Contents("C:\data\supermarket_large_dataset.parquet")),
    Kept = Table.SelectColumns(Source, {"transaction_line_id", "transaction_date", "customer_id",
        "payment_status", "product_category", "payment_method", "sales_channel",
        "quantity", "units_sold", "net_sales", "gross_profit", "refund_amount"}),
    Typed = Table.TransformColumnTypes(Kept, {{"transaction_date", type date},
        {"quantity", Int64.Type}, {"units_sold", Int64.Type}, {"net_sales", type number},
        {"gross_profit", type number}, {"refund_amount", type number}})
in
    Typed
```

## 2. Date table (Modeling > New table)

```dax
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2023, 1, 1 ), DATE ( 2024, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Month", FORMAT ( [Date], "yyyy-MM" )
)
```

Mark it as a date table, then relate `Date[Date]` (one) to `Sales[transaction_date]` (many).

## 3. Quantity check column (New column on Sales)

```dax
Quantity Check = IF ( Sales[quantity] = Sales[units_sold], "Match", "Mismatch" )
```

## 4. Measures (New measure, one at a time)

```dax
Net Sales = CALCULATE ( SUM ( Sales[net_sales] ), Sales[payment_status] = "Completed" )

Gross Profit = CALCULATE ( SUM ( Sales[gross_profit] ), Sales[payment_status] = "Completed" )

Gross Margin % = DIVIDE ( [Gross Profit], [Net Sales] )

Transaction Lines = CALCULATE ( COUNTROWS ( Sales ), Sales[payment_status] = "Completed" )

Items = CALCULATE ( SUM ( Sales[quantity] ), Sales[payment_status] = "Completed" )

Customers = CALCULATE ( DISTINCTCOUNT ( Sales[customer_id] ), Sales[payment_status] = "Completed" )

Average Line Sale = DIVIDE ( [Net Sales], [Transaction Lines] )

Refunds = CALCULATE ( SUM ( Sales[refund_amount] ), Sales[payment_status] = "Completed" )

Net Sales PY = CALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )

YoY Growth % =
IF (
    HASONEVALUE ( 'Date'[Year] ),
    DIVIDE ( [Net Sales] - [Net Sales PY], [Net Sales PY] )
)
```

Format `Gross Margin %` and `YoY Growth %` as percentages.

## 5. Page layout

| Area | Visual | Fields |
|---|---|---|
| Top | Slicers | `Date[Year]`, `Sales[Quantity Check]` |
| Row 1 | Cards | Net Sales, Gross Margin %, Transaction Lines, Customers, Average Line Sale, Refunds, YoY Growth % |
| Middle | Line chart | `Date[Month]`, Net Sales |
| Bottom left | Bar chart | `product_category`, Net Sales (Top N filter: 10) |
| Bottom middle | Bar chart | `payment_method`, Net Sales |
| Bottom right | Donut chart | `sales_channel`, Net Sales |

YoY Growth % is blank unless one year is selected, and also for 2023, which has no prior year.

## 6. Check your numbers (no slicers selected)

| Measure | Expected |
|---|---|
| Net Sales | about 9.92M |
| Gross Margin % | 36.0% |
| Transaction Lines | 113,931 |
| Customers | 73,561 |
| Refunds | about 180.8K |

## 7. Add to GitHub

Save as `supermarket_kpi.pbix`, take a screenshot of the page as `dashboard.png`, and upload both to a `powerbi` folder. Show the image in your README:

```markdown
![Supermarket KPI dashboard](powerbi/dashboard.png)
```

If the `.pbix` is over 25 MB, attach it to a release instead.
