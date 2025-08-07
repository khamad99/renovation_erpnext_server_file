# Renovation Dashboard
## Frontend
Call renovation_erpnext.renovation_dashboard.get_dashboards
This will return a list of dashboards. There are two kinds of executions. `eval` and `cmd`.

To get all dashboards, invoke `renovation_erpnext.renovation_dashboard_def.get_all_dashboards`

A sample meta info about a dasbboard:
`type: pie, lines, change, bars`
```
{
  title: _______
  subtitle: _______
  type: lines,
  exc_type: eval | cmd
  eval_code: _________
  cmd: ________
  options: Today, This Week, This Month // comma seperated
}
```

Options will be sent as args.option to backend
## Examples
### Lines
#### Meta:
```
{
  title: _______
  subtitle: _______
  type: lines
  exc_type: cmd
  cmd: renovation_erpnext.renovation_dashboard.sales_summary.get_data
}
```
#### Data:
```
{
  xlabel: ______
  ylabel: ______
  data: [
    {
      label: _______
      values: [[x,y], [x,y], [x,y]]
      color: optional
    },
    {
      label: _______
      values: [[x,y], [x,y], [x,y]]
    }
  ]
}
```

### Simple
Plain value
```
Meta:
{ title: __,  subtitle: ___, type: simple exc_type: cmd, cmd: ___ }

Data:
{ value: $2bn }
```

### Pie Chart
#### Meta:
```
{
  title: ________ 
  subtitle: _______
  type: pie
  exc_type: cmd
  cmd: renovation_erpnext.renovation_dashboard.sales_summary.get_context
}
```

#### Data:
```
{
  data: [
    {
      label: _______
      value: 100
      color: optional
    },
    {
      label: _______
      value: 200
    }
  ]
}
```

### Bar Graph
#### Meta:
```
{
  title: ________ 
  subtitle: ________
  type: bar
  exc_type: cmd
  cmd: renovation_erpnext.renovation_dashboard.sales_summary.get_data
}
```

#### Data:
```
{
  xlabel: ___________
  ylabel: ___________
  grouped: true | false
  group_labels: [label1, label2, label3]
  data: [
    {
      label: _______
      value: 100 // if ungrouped
      values: [value1, value2, value3] // grouped
      color: optional
    },
    {
      label: _______
      value: 200 // if ungrouped
    }
  ]
}
```
Grouped:                                              Ungrouped:

### Percent
#### Meta:
```
{
title: ________ 
subtitle: ________
type: bar
exc_type: cmd
cmd: renovation_erpnext.renovation_dashboard.sales_summary.get_data
}
```
#### Data:
```
{
  value: 72 
}
```

### Change
Change is the amount changed between TWO instances
Something like shown in the image.
Maybe show the absolute values along with percentage change ?

#### Meta:
```
{
  title: ________ 
  subtitle: ________
  type: change
  exc_type: cmd
  cmd: renovation_erpnext.renovation_dashboard.sales_summary.get_data
}
```
#### Data:
```
{
  before: {
    label: May
    value: 203$
  }
  now: {
    label: Jun
    value: $214
  }
  change: 5.42%
  positive: true // use this to indicate positive change
}
```

## Backend
`renovation_erpnext.renovation_dashboard_def` module will be dedicated for this purpose

### DocTypes
#### Renovation Dashboard
A doctype for meta information regarding the dashboards
```
.enabled
.title
.subtitle
.type: lines | bar | pie | change | simple
.exc_type: eval | cmd
.eval_code
.cmd
.roles //perm
```

#### Renovation Dashboard Param
```
.param
.type
```

### Files & Methods
__init__.py
get_dashboards(user=None)
If user = None, user = frappe.session.user
Reads current user’s roles
Gets all the dashboards applicable to this role and returns their meta
./selling/
sales.py
./accounts/
profit_and_loss.py
./stocks/
./buying/

All the subfolders will be filled with standard dashboards as required
