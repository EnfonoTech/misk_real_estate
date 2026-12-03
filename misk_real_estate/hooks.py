# misk_real_estate hooks

app_name = "misk_real_estate"
app_title = "Misk Real Estate"
app_publisher = "Enfono Technologies"
app_description = "Real estate booking and PDC management for Misk Group"
app_email = "sayanth@enfono.com"
app_license = "mit"

# ── Assets ────────────────────────────────────────────────────────────────────
app_include_css = ["/assets/misk_real_estate/css/misk_real_estate.css"]
app_include_js  = [
    "/assets/misk_real_estate/js/misk_icons.js",
    # Shared form behaviour for the Voucher Entry screens — must load
    # before the per-doctype scripts, which are only thin calls into it.
    "/assets/misk_real_estate/js/voucher_common.js",
]

# ── B3: PDC Auto-Invoice Scheduler ────────────────────────────────────────────
# Runs daily. The configured day-of-month is read from Misk Real Estate Settings
# (invoice_day, default 5) — auto_invoice.run() skips if today is not that day.
scheduler_events = {
    "daily_long": [
        "misk_real_estate.pdc_management.cron.auto_invoice.run"
    ],
    # Release units whose Reservation validity period has passed without conversion
    "daily": [
        "misk_real_estate.real_estate.doctype.reservation.reservation.release_expired_reservations"
    ]
}

# ── Doc Events ────────────────────────────────────────────────────────────────
doc_events = {
    # Applies any matching Posting Date Naming Rule (see that doctype + the
    # real_estate/custom/posting_date_naming.py module) on every doctype's
    # insert — a no-op wherever no such rule exists, so a new doctype only
    # needs a Posting Date Naming Rule created from the UI, never a new hook.
    "*": {
        "autoname": "misk_real_estate.real_estate.custom.posting_date_naming.set_name_from_rule",
    },
    "Quotation": {
        "before_validate": "misk_real_estate.real_estate.custom.quotation_hooks.before_validate",
    },
    # Keep Property Booking advance-payment status in sync with its invoices/payments
    "Sales Invoice": {
        "on_submit": "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_sales_invoice_change",
        "on_cancel": [
            "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_sales_invoice_change",
            "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_sales_invoice_cancel",
        ],
        "on_update_after_submit": "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_sales_invoice_change",
        "on_trash": "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_sales_invoice_trash",
    },
    "Payment Entry": {
        "on_submit": "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_payment_entry_change",
        # Cancelling a Payment Entry is the undo for a PDC clearance — it rolls
        # the cheque back to its pre-clearance state, and stops the Desk from
        # offering to cancel the whole Property Booking along with it.
        "on_cancel": [
            "misk_real_estate.pdc_management.doctype.pdc_entry.pdc_entry.on_payment_entry_cancel",
            "misk_real_estate.real_estate.doctype.property_booking.property_booking.on_payment_entry_change",
        ],
    },
    # Multi-company: a child Building/Item Group inherits its company from its
    # parent when blank (one-time copy-down, not a live recompute).
    "Item Group": {
        "validate": "misk_real_estate.real_estate.custom.item_group_hooks.validate",
    },
    # A unit's own company defaults from its Building (Item Group), else
    # Misk Real Estate Settings' default company, when left blank.
    "Item": {
        "validate": "misk_real_estate.real_estate.custom.item_hooks.validate",
    },
    # Default an Attendance row's project from the employee's active Employee
    # Project Assignment when left blank (a manually-chosen project is never
    # overridden).
    "Attendance": {
        "validate": "misk_real_estate.wps.attendance_hooks.validate",
    },
    # Keep Salary Slip's overtime_hours in sync with submitted Attendance over
    # its own pay period.
    "Salary Slip": {
        "validate": "misk_real_estate.wps.attendance_hooks.set_salary_slip_overtime_hours",
    },
}

# ── Fixtures — run `bench export-fixtures` before every commit ────────────────
fixtures = [
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "in", ["Payment Entry", "Sales Invoice", "Customer", "Supplier", "Employee", "Attendance", "Shift Assignment", "Salary Slip", "Payroll Entry", "Item", "Item Group", "Quotation", "Quotation Item", "Price List", "Lead", "Leave Application", "Leave Type"]],
            # Excludes fields that belong to OTHER installed apps/core regional
            # setup on a shared doctype (e.g. Sales Invoice) — the dt filter
            # above can't tell those apart on its own. cms_ipc_ref
            # (construction_management_suite) got swept into this export that
            # way once already: it referenced a doctype ("Interim Payment
            # Certificate") that doesn't exist on any site without that app
            # installed, breaking `bench migrate` there. exempt_from_sales_tax
            # (ERPNext's US regional setup) is the same kind of accident, just
            # not currently broken since it's a plain Check field. Add future
            # re-export accidents here as they're found.
            ["name", "not in", [
                "Sales Invoice-cms_ipc_ref",
                "Quotation-exempt_from_sales_tax",
                "Sales Invoice-exempt_from_sales_tax",
                "Customer-exempt_from_sales_tax",
            ]]
        ]
    },
    {
        "dt": "Property Setter",
        "filters": [["doc_type", "in", ["Sales Order", "Property Booking", "Item", "Quotation Item", "Sales Invoice", "Attendance", "Gratuity"]]]
    },
    {
        "dt": "Translation",
        "filters": [["source_text", "=", "Quotation"]]
    },
    {
        "dt": "Workflow State",
        "filters": [["workflow_state_name", "in", [
            "Draft", "Pending Sales Approval", "Pending Finance Approval",
            "Pending Management Approval", "Confirmed", "Rejected",
            "Pending GM Approval", "Approved"
        ]]]
    },
    {
        # Must import BEFORE Workflow — transitions link to these masters
        "dt": "Workflow Action Master",
        "filters": [["workflow_action_name", "in", [
            "Approve", "Reject", "Submit for Approval", "Resubmit"
        ]]]
    },
    {
        "dt": "Workflow",
        "filters": [["document_type", "in", ["Quotation", "Property Booking", "Reservation"]]]
    },
    {
        "dt": "Role",
        "filters": [["name", "like", "Misk%"]]
    },
    {
        # The dashboard cards used by the Misk Real Estate workspace
        "dt": "Number Card",
        "filters": [["name", "in", ["Available Units", "Active Bookings", "Pending PDCs as of Today", "Bounced PDCs", "Draft Invoices", "Unpaid Invoices", "Sent to Bank PDCs", "Deposited PDCs"]]]
    },
    {
        "dt": "Item",
        # OA-FEE must export with item_defaults EMPTY. ERPNext adds a defaults
        # row the moment the item is opened on a site, and a re-export then
        # ships that site's own company and warehouse to every other site -
        # production ended up with a default pointing at the dev company
        # "misk" and warehouse "Stores - M", neither of which exists there.
        # Child rows can't be excluded by a filter, so strip them by hand after
        # `bench export-fixtures`. OA-FEE is a service item; it has no use for
        # a warehouse on any site.
        "filters": [["item_code", "=", "OA-FEE"]]
    },
    {
        "dt": "Price List",
        "filters": [["name", "in", ["Full Payment", "50% DP Plan", "20% DP Plan"]]]
    },
    {
        "dt": "Payment Plan"
    },
    {
        "dt": "Salary Component",
        "filters": [["name", "=", "Social Security"]]
    },
    {
        "dt": "Unit Type"
    },
    {
        "dt": "Floor"
    },
    {
        "dt": "Workspace",
        "filters": [["name", "=", "Misk Real Estate"]]
    },
    {
        "dt": "Print Format",
        "filters": [["name", "=", "Sales Agreement (Arabic)"]]
    },
]

doctype_js = {
    "Quotation":      "real_estate/custom/quotation.js",
    "Item":           "real_estate/custom/item.js",
    "Payment Entry":  "real_estate/custom/payment_entry.js",
    "Attendance":     "wps/custom/attendance.js",
    "Salary Slip":    "wps/custom/salary_slip.js",
    "Leave Application": "wps/custom/leave_application.js",
}

doctype_list_js = {
    "Item":             "real_estate/custom/item_list.js",
    "Quotation":        "real_estate/custom/quotation_list.js",
    "Property Booking": "real_estate/doctype/property_booking/property_booking_list.js",
}

# ── Naming ────────────────────────────────────────────────────────────────────
# .PYYYY./.PYY./.PMM. = year (4- or 2-digit) / month of a Posting Date Naming
# Rule's Date Field (default posting_date, falling back to transaction_date).
# Frappe's built-in .YYYY./.YY./.MM. always mean "today" — see
# real_estate/custom/posting_date_naming.py.
naming_series_variables = {
    "PYYYY": "misk_real_estate.real_estate.custom.posting_date_naming.parse_naming_series_variable",
    "PYY": "misk_real_estate.real_estate.custom.posting_date_naming.parse_naming_series_variable",
    "PMM": "misk_real_estate.real_estate.custom.posting_date_naming.parse_naming_series_variable",
}

# CustomSalarySlip: substitutes the leave/LWP lookup window with the
# Attendance Cutoff Date scheme (misk_real_estate/wps/custom_salary_slip.py)
# instead of the slip's own full calendar-month start_date/end_date.
override_doctype_class = {
    "Salary Slip": "misk_real_estate.wps.custom_salary_slip.CustomSalarySlip",
    "Gratuity": "misk_real_estate.wps.custom_gratuity.CustomGratuity",
    "Leave Encashment": "misk_real_estate.wps.custom_leave_encashment.CustomLeaveEncashment",
    "Leave Application": "misk_real_estate.wps.custom_leave_application.CustomLeaveApplication",
}
