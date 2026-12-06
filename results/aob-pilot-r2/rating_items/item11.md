# item11 (scenario 2)

## Question

```
During a maintenance review at the main site, reliability engineers are separating failure-driven corrective work from routine preventive and predictive activity. Please count how many work orders at the main site describe corrective action taken in response to an identified failure or defect. Exclude scheduled preventive maintenance and exploratory or investigative jobs where no failure has been confirmed. Return only the final count as a single integer. Do not include anything beyond this.
```

## Ground truth

```
1
```

## Tool calls

### 1. `wo__list_workorders`

Arguments:

```
{"site_id": "MAIN"}
```

Output:

```
{
  "site_id": "MAIN",
  "status": null,
  "labor_code": null,
  "total": 2,
  "work_orders": [
    {
      "wonum": "1000046",
      "description": "Bearing wear failure mode on Pump 3 - corrective action",
      "description_longdescription": null,
      "siteid": "MAIN",
      "orgid": null,
      "assetnum": "PUMP3",
      "location": "MAIN-PUMPHOUSE",
      "status": "APPR",
      "status_date": null,
      "worktype": "CM",
      "wopriority": 1,
      "reportdate": "2020-05-02T10:45:00+00:00",
      "reportedby": "AGENT.FMSR",
      "failurecode": "BEARING-WEAR",
      "parent": null,
      "taskid": null,
      "lead": null,
      "jpnum": null,
      "schedstart": null,
      "schedfinish": null,
      "targstartdate": null,
      "targcompdate": "2020-05-03T12:00:00+00:00",
      "actstart": null,
      "actfinish": null,
      "estlabhrs": 6.0,
      "actlabhrs": null,
      "estlabcost": null,
      "actlabcost": null,
      "estmatcost": 320.0,
      "actmatcost": null,
      "estservcost": null,
      "actservcost": null,
      "esttoolcost": null,
      "acttoolcost": null,
      "estatapprtotalcost": null,
      "esttotalcost": null,
      "acttotalcost": null,
      "wplabor": [
        {
          "laborcode": "MECHTECH2",
          "craft": "MECH",
          "laborhrs": 6.0,
          "startdate": "2020-05-03T07:00:00+00:00"
        }
      ],
      "aob_source": null,
      "aob_asset_class": null,
      "_id": "wo:MAIN:1000046",
      "dataset": "workorder",
      "type": "workorder"
    },
    {
      "wonum": "1000045",
      "description": "Investigate anomaly on Chiller 6 condenser water flow",
      "description_longdescription": null,
      "siteid": "MAIN",
      "orgid": null,
      "assetnum": "CHILLER6",
      "location": "MAIN-MECH-CH6",
      "status": "WAPPR",
      "status_date": null,
      "worktype": "PdM",
      "wopriority": 2,
      "reportdate": "2020-04-28T09:15:00+00:00",
      "reportedby": "AGENT.TSFM",
      "failurecode": null,
      "parent": null,
      "taskid": null,
      "lead": null,
      "jpnum": null,
      "schedstart": null,
      "schedfinish": null,
      "targstartdate": "2020-04-29T08:00:00+00:00",
      "targcompdate": "2020-04-30T17:00:00+00:00",
      "actstart": null,
      "actfinish": null,
      "estlabhrs": 4.0,
      "actlabhrs": null,
      "estlabcost": null,
      "actlabcost": null,
      "estmatcost": null,
      "actmatcost": null,
      "estservcost": null,
      "actservcost": null,
      "esttoolcost": null,
      "acttoolcost": null,
      "estatapprtotalcost": null,
      "esttotalcost": null,
      "acttotalcost": null,
      "wplabor": [
        {
          "laborcode": "HVACTECH1",
          "craft": "HVAC",
          "laborhrs": 4.0,
          "startdate": "2020-04-29T08:00:00+00:00"
        }
      ],
      "aob_source": null,
      "aob_asset_class": null,
      "_id": "wo:MAIN:1000045",
      "dataset": "workorder",
      "type": "workorder"
    }
  ],
  "message": "Found 2 work order(s)."
}
```


## Final answer

```
\boxed{1}
```
