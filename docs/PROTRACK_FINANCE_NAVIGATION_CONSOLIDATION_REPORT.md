# Finance navigation consolidation

Status: **PASS** for navigation placement. Calculations were not changed.

## What changed

Analytics and Predictive Intelligence are no longer separate top-level Operations items. They are children of Finance:

- Analytics → `/analytics`
- Predictive Intelligence → `/predictive`

Finance itself still opens `/finance`. Management Cockpit stays its own item. Direct addresses continue to work. A user who can open Analytics or Predictive Intelligence but not Finance still gets one combined entry instead of losing the links.

No finance calculation, invoice, or label file was edited. The restored currency regression test was not modified.

## Browser check

On the isolated app, Finance expands to Analytics and Predictive Intelligence. `/analytics` opened the Analytics page. `/predictive` opened Predictive Intelligence. At 390px width the predictive page title, refresh action, and forecast cards remained usable. The last tab label is clipped, which matches the existing tab row.
