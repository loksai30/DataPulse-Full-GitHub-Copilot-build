import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import APIClient

st.set_page_config(page_title="DataPulse", page_icon="📈", layout="wide")
api = APIClient()
st.title("DataPulse")
st.caption("Catch silent data failures before dashboards do.")

pages = [
    "Overview",
    "Connections",
    "Datasets",
    "Quality checks",
    "Anomalies",
    "Alerts",
    "Scan history",
    "Lineage",
    "Failure simulation lab",
    "Reports",
]
page = st.sidebar.radio("Workspace", pages)

try:
    if page == "Overview":
        datasets = api.get("/api/datasets")
        alerts = api.get("/api/alerts", status="OPEN")
        scans = api.get("/api/scans", limit=20)
        a, b, c = st.columns(3)
        a.metric("Discovered datasets", len(datasets))
        b.metric("Open alerts", len(alerts))
        c.metric("Recent scans", len(scans))
        if scans:
            frame = pd.DataFrame(scans)
            st.subheader("Recent scan activity")
            st.dataframe(
                frame[["id", "dataset_id", "status", "created_at"]], use_container_width=True
            )
        else:
            st.info("No scans yet. Discover a dataset and trigger its first scan.")
        if alerts:
            st.subheader("Open incidents")
            st.dataframe(pd.DataFrame(alerts), use_container_width=True)
        profiles = []
        for dataset in datasets:
            history = api.get(f"/api/datasets/{dataset['id']}/history", limit=30)
            profiles.extend(history)
        if profiles:
            st.subheader("Historical row counts")
            frame = pd.DataFrame(profiles)
            st.plotly_chart(
                px.line(frame, x="scanned_at", y="row_count", color="dataset_id"),
                use_container_width=True,
            )
    elif page == "Connections":
        st.subheader("PostgreSQL connections")
        st.dataframe(pd.DataFrame(api.get("/api/connections")), use_container_width=True)
        with st.form("new_connection"):
            st.write("Register connection")
            values = {
                "name": st.text_input("Connection name"),
                "host": st.text_input("Host", "source-db"),
                "port": st.number_input("Port", 1, 65535, 5432),
                "database": st.text_input("Database"),
                "username": st.text_input("Username"),
                "password": st.text_input("Password", type="password"),
                "sslmode": st.selectbox(
                    "SSL mode", ["prefer", "require", "verify-full", "disable"]
                ),
                "description": st.text_input("Description"),
            }
            if st.form_submit_button("Add connection"):
                st.success(f"Connection {api.post('/api/connections', values)['name']} saved.")
        connection_id = st.number_input("Connection ID", min_value=1, step=1)
        left, right = st.columns(2)
        if left.button("Test connection"):
            st.json(api.post(f"/api/connections/{connection_id}/test"))
        if right.button("Discover tables"):
            st.json(api.post(f"/api/connections/{connection_id}/discover"))
    elif page == "Datasets":
        datasets = api.get("/api/datasets")
        st.dataframe(pd.DataFrame(datasets), use_container_width=True)
        if datasets:
            chosen = st.selectbox(
                "Dataset", datasets, format_func=lambda d: f"{d['schema']}.{d['table']}"
            )
            left, right = st.columns(2)
            if left.button("Scan now"):
                st.json(api.post(f"/api/datasets/{chosen['id']}/scan"))
            if right.button("Enable hourly monitoring"):
                st.json(
                    api.patch(
                        f"/api/datasets/{chosen['id']}/monitor",
                        {"enabled": True, "interval_minutes": 60},
                    )
                )
            try:
                st.json(api.get(f"/api/datasets/{chosen['id']}/profile"))
            except Exception:
                st.info("No profile exists yet.")
    elif page == "Alerts":
        status = st.selectbox("Status", ["OPEN", "ACKNOWLEDGED", "RESOLVED"])
        alerts = api.get("/api/alerts", status=status)
        st.dataframe(pd.DataFrame(alerts), use_container_width=True)
        if alerts:
            alert = st.selectbox("Alert to update", alerts, format_func=lambda a: a["title"])
            col1, col2 = st.columns(2)
            if col1.button("Acknowledge"):
                st.json(api.post(f"/api/alerts/{alert['id']}/acknowledge"))
            if col2.button("Resolve"):
                st.json(api.post(f"/api/alerts/{alert['id']}/resolve"))
    elif page == "Quality checks":
        datasets = api.get("/api/datasets")
        checks = api.get("/api/checks")
        st.subheader("Configured rules")
        st.dataframe(pd.DataFrame(checks), use_container_width=True)
        if datasets:
            with st.form("new_check"):
                dataset = st.selectbox(
                    "Dataset",
                    datasets,
                    format_func=lambda d: f"{d['schema']}.{d['table']}",
                )
                name = st.text_input("Rule name")
                check_type = st.selectbox(
                    "Rule type",
                    [
                        "NOT_NULL",
                        "NULL_PERCENTAGE",
                        "UNIQUE",
                        "COMPOSITE_UNIQUE",
                        "ROW_COUNT",
                        "NUMERIC_RANGE",
                        "EXPECTED_SCHEMA",
                    ],
                )
                column = st.text_input("Column (where applicable)")
                numeric_limit = st.number_input("Threshold", value=0.0)
                composite_columns = st.text_input("Composite columns (comma separated)")
                if st.form_submit_button("Add quality rule"):
                    config = {}
                    if check_type in {"NOT_NULL", "NULL_PERCENTAGE", "UNIQUE", "NUMERIC_RANGE"}:
                        config["column"] = column
                    if check_type == "NULL_PERCENTAGE":
                        config["max_pct"] = numeric_limit
                    elif check_type == "ROW_COUNT":
                        config["min"] = int(numeric_limit)
                    elif check_type == "NUMERIC_RANGE":
                        config["min"] = numeric_limit
                    elif check_type == "COMPOSITE_UNIQUE":
                        config["columns"] = [
                            part.strip() for part in composite_columns.split(",") if part.strip()
                        ]
                    if check_type == "EXPECTED_SCHEMA":
                        config["columns"] = {c["name"]: c["type"] for c in dataset["columns"]}
                    created = api.post(
                        "/api/checks",
                        {"name": name, "check_type": check_type, "config": config},
                        dataset_id=dataset["id"],
                    )
                    st.success(f"Created rule {created['name']}.")
            if checks:
                check = st.selectbox("Rule actions", checks, format_func=lambda c: c["name"])
                action_col, enabled_col, delete_col = st.columns(3)
                if action_col.button("Execute scan"):
                    st.json(api.post(f"/api/checks/{check['id']}/execute"))
                if enabled_col.button("Toggle enabled"):
                    st.json(
                        api.patch(f"/api/checks/{check['id']}", {"enabled": not check["enabled"]})
                    )
                if delete_col.button("Delete rule"):
                    api.delete(f"/api/checks/{check['id']}")
                    st.success("Rule deleted.")
        else:
            st.info("Discover a PostgreSQL dataset before adding a rule.")
    elif page == "Anomalies":
        alerts = api.get("/api/alerts", limit=200)
        anomaly_alerts = [
            item
            for item in alerts
            if "row-count" in item["title"].lower() or "scan failed" in item["title"].lower()
        ]
        st.caption("Anomaly notifications are sourced from persisted monitoring alerts.")
        if anomaly_alerts:
            st.dataframe(pd.DataFrame(anomaly_alerts), use_container_width=True)
        else:
            st.info("No volume anomalies or failed scans have been stored.")
    elif page == "Scan history":
        scans = api.get("/api/scans", limit=200)
        st.dataframe(pd.DataFrame(scans), use_container_width=True)
        if scans:
            scan = st.selectbox(
                "Scan details", scans, format_func=lambda s: f"#{s['id']} {s['status']}"
            )
            st.json(api.get(f"/api/scans/{scan['id']}"))
    elif page == "Lineage":
        graph = api.get("/api/lineage")
        st.caption(
            "Edges are manually configured dependencies; lineage is not inferred comprehensively."
        )
        st.dataframe(pd.DataFrame(graph["nodes"]), use_container_width=True)
        st.dataframe(pd.DataFrame(graph["edges"]), use_container_width=True)
        if graph["edges"]:
            nodes = {n["id"]: n["name"] for n in graph["nodes"]}
            edges = pd.DataFrame(graph["edges"])
            edges["upstream"] = edges["upstream_id"].map(nodes)
            edges["downstream"] = edges["downstream_id"].map(nodes)
            st.plotly_chart(
                px.scatter(edges, x="upstream", y="downstream", color="source"),
                use_container_width=True,
            )
        with st.form("lineage"):
            upstream = st.number_input("Upstream dataset ID", min_value=1, step=1)
            downstream = st.number_input("Downstream dataset ID", min_value=1, step=1)
            if st.form_submit_button("Add dependency"):
                st.json(
                    api.post(
                        "/api/lineage/edges", {"upstream_id": upstream, "downstream_id": downstream}
                    )
                )
    elif page == "Failure simulation lab":
        lab = api.get("/api/demo/scenarios")
        st.subheader("Bundled demonstration database only")
        if not lab["enabled"]:
            st.warning("Demo mutations are disabled by server configuration.")
        else:
            scenarios = lab["scenarios"]
            scenario = st.selectbox("Failure scenario", scenarios, format_func=lambda s: s["title"])
            st.write(scenario["description"])
            apply_col, reset_col = st.columns(2)
            if apply_col.button("Apply scenario", disabled=not lab["enabled"]):
                result = api.post(f"/api/demo/scenarios/{scenario['id']}/run")
                st.success(f"{result['title']} applied; affected rows: {result['affected_rows']}.")
            if reset_col.button("Reset bundled demo data"):
                st.json(api.post("/api/demo/reset"))
            connections = api.get("/api/connections")
            demo_connection = next(
                (
                    item
                    for item in connections
                    if item["host"] == "source-db"
                    and item["database"] == "shop"
                    and item["username"] == "demo_ro"
                ),
                None,
            )
            if demo_connection:
                if st.button("Refresh bundled demo discovery"):
                    st.json(api.post(f"/api/connections/{demo_connection['id']}/discover"))
                datasets = [
                    item
                    for item in api.get("/api/datasets")
                    if item["connection_id"] == demo_connection["id"]
                ]
                if datasets:
                    dataset = st.selectbox(
                        "Demo dataset to scan",
                        datasets,
                        format_func=lambda d: f"{d['schema']}.{d['table']}",
                    )
                    if st.button("Scan demo dataset"):
                        run = api.post(f"/api/datasets/{dataset['id']}/scan")
                        st.json(api.get(f"/api/scans/{run['id']}"))
            else:
                st.info(
                    "Register the bundled source on the Connections page with host "
                    "`source-db`, database `shop`, and the read-only `demo_ro` account."
                )
    else:
        st.subheader("Stored reports")
        report_type = st.selectbox("Report", ["quality", "alerts"])
        rows = api.get(f"/api/reports/{report_type}")
        frame = pd.DataFrame(rows)
        st.dataframe(frame, use_container_width=True)
        st.download_button(
            "Download CSV", frame.to_csv(index=False), f"{report_type}.csv", "text/csv"
        )
except Exception as exc:
    st.error(f"DataPulse API request failed: {exc}")
