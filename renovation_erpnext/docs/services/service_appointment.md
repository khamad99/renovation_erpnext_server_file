# Service Appointment Doctype Reference

## Intended Scenario
For all Service related appointments. Services can be generally categorized into two types;
- On Site (Salon, Healthcare)  
Customer visits shop, we expect Customer to show up
- Off Site (Plumpers, Electricians)  
Employee visits customer

## Fields

- `posting_date`
- `posting_time` Date & time of Appointment
- service_type  
    - On Site
    - Off Site
- `service_date`
- `service_time` Expected date & time of service
- customer
- employee
- service (Item)
- note

## Document States
- _State_ (0): docstatus = 0; Draft document
- _State_ (1): docstatus = 1; Submitted document
- Blue are final document states

![States](assets/service_appointment_states.png)

## Workflow
Appointment is `Approved` only when an Employee is assigned to the document.

![Workflow](assets/service_appointment_workflow.png)