# # app.py
# import streamlit as st
# import pandas as pd
# import plotly.graph_objects as go
# from solver import solve_transportation, sensitivity_analysis
# from whatif import render_whatif

# # --- Page config ---
# st.set_page_config(
#     page_title="Transportation Model Optimizer",
#     page_icon="🚚",
#     layout="wide",
# )

# st.title("🚚 Transportation Model Optimizer")
# st.caption("Linear Programming with Sensitivity Analysis")

# # ─────────────────────────────────────────────
# # SIDEBAR — problem size inputs
# # ─────────────────────────────────────────────
# with st.sidebar:
#     st.header("Problem setup")
#     num_sources = st.number_input("Number of sources", min_value=2, max_value=50, value=3, step=1)
#     num_dests   = st.number_input("Number of destinations", min_value=2, max_value=50, value=3, step=1)
#     st.divider()
#     st.info("Fill in the tables on the right, then click **Solve**.")

# # ─────────────────────────────────────────────
# # TABS
# # ─────────────────────────────────────────────
# tab1, tab2 = st.tabs(["🔢 Solver", "🔄 What-if analysis"])

# with tab1:

#     # ── Data entry ───────────────────────────────────────────────────────
#     st.subheader("1. Enter problem data")

#     col1, col2 = st.columns(2)

#     with col1:
#         st.markdown("**Supply (units available at each source)**")
#         supply_df = pd.DataFrame(
#             {"Supply": [100] * num_sources},
#             index=[f"Source {i+1}" for i in range(num_sources)],
#         )
#         supply_input = st.data_editor(supply_df, use_container_width=True, key="supply")

#     with col2:
#         st.markdown("**Demand (units required at each destination)**")
#         demand_df = pd.DataFrame(
#             {"Demand": [100] * num_dests},
#             index=[f"Dest {j+1}" for j in range(num_dests)],
#         )
#         demand_input = st.data_editor(demand_df, use_container_width=True, key="demand")

#     st.markdown("**Cost matrix (cost per unit shipped from source i to destination j)**")
#     cost_data  = {f"Dest {j+1}": [1] * num_sources for j in range(num_dests)}
#     cost_df    = pd.DataFrame(cost_data, index=[f"Source {i+1}" for i in range(num_sources)])
#     cost_input = st.data_editor(cost_df, use_container_width=True, key="costs")

#     st.divider()

#     # ── Solve button ─────────────────────────────────────────────────────
#     if st.button("Solve", type="primary", use_container_width=True):

#         supply = supply_input["Supply"].tolist()
#         demand = demand_input["Demand"].tolist()
#         costs  = cost_input.values.tolist()

#         if any(v <= 0 for v in supply + demand):
#             st.error("All supply and demand values must be greater than zero.")
#             st.stop()

#         if any(c < 0 for row in costs for c in row):
#             st.error("Cost values cannot be negative.")
#             st.stop()

#         with st.spinner("Solving..."):
#             result = solve_transportation(supply, demand, costs)

#         if result["status"] != "Optimal":
#             st.error("No optimal solution found. Please check your inputs.")
#             st.stop()

#         # Store in session state so what-if tab can access it
#         st.session_state["last_supply"] = supply
#         st.session_state["last_demand"] = demand
#         st.session_state["last_costs"]  = costs
#         st.session_state["last_result"] = result

#         # ── Results ──────────────────────────────────────────────────────
#         st.subheader("2. Results")
#         st.success(f"✅ Optimal solution found — **Total cost: {result['total_cost']:,.2f}**")

#         st.markdown("**Allocation matrix (units shipped)**")
#         alloc_data = result["allocations"]
#         # Display only the real (original) part of the allocation matrix
#         real_alloc = [row[:len(demand)] for row in alloc_data[:len(supply)]]
#         alloc_df = pd.DataFrame(
#             real_alloc,
#             index=[f"Source {i+1}" for i in range(len(supply))],
#             columns=[f"Dest {j+1}" for j in range(len(demand))],
#         )
#         st.dataframe(
#             alloc_df.style.highlight_between(left=0.01, right=1e9, color="#d4f1e4"),
#             use_container_width=True,
#         )

#         # ── Network graph (original nodes only) ──────────────────────────
#         st.markdown("**Route network (optimal allocations)**")

#         num_orig_src = len(supply)
#         num_orig_dst = len(demand)

#         source_labels = [f"Source {i+1}" for i in range(num_orig_src)]
#         dest_labels   = [f"Dest {j+1}"   for j in range(num_orig_dst)]
#         node_labels   = source_labels + dest_labels
#         node_x = [0.1] * num_orig_src + [0.9] * num_orig_dst
#         node_y = (
#             [i / max(num_orig_src - 1, 1) for i in range(num_orig_src)]
#             + [j / max(num_orig_dst - 1, 1) for j in range(num_orig_dst)]
#         )

#         edge_traces = []
#         annotations = []

#         for i in range(num_orig_src):
#             for j in range(num_orig_dst):
#                 units = alloc_data[i][j]
#                 if units and units > 0.01:
#                     x0, y0 = node_x[i], node_y[i]
#                     x1, y1 = node_x[num_orig_src + j], node_y[num_orig_src + j]
#                     edge_traces.append(go.Scatter(
#                         x=[x0, x1, None], y=[y0, y1, None],
#                         mode="lines",
#                         line=dict(width=max(1, units / max(supply) * 8), color="#1D9E75"),
#                         hoverinfo="text",
#                         text=f"Source {i+1} → Dest {j+1}: {units:.0f} units (cost/unit: {costs[i][j]})",
#                         showlegend=False,
#                     ))
#                     annotations.append(dict(
#                         x=(x0 + x1) / 2, y=(y0 + y1) / 2,
#                         text=f"{units:.0f}",
#                         showarrow=False,
#                         font=dict(size=11, color="#0F6E56"),
#                         bgcolor="rgba(255,255,255,0.7)",
#                     ))

#         node_trace = go.Scatter(
#             x=node_x, y=node_y,
#             mode="markers+text",
#             marker=dict(
#                 size=48,
#                 color=["#185FA5"] * num_orig_src + ["#0F6E56"] * num_orig_dst,
#                 line=dict(width=2, color="white"),
#             ),
#             text=node_labels,
#             textposition="middle center",
#             textfont=dict(color="white", size=11),
#             hoverinfo="text",
#             hovertext=(
#                 [f"{l}<br>Supply: {supply[i]}" for i, l in enumerate(source_labels)]
#                 + [f"{l}<br>Demand: {demand[j]}" for j, l in enumerate(dest_labels)]
#             ),
#             showlegend=False,
#         )

#         fig = go.Figure(data=edge_traces + [node_trace])
#         fig.update_layout(
#             annotations=annotations,
#             xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
#             yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
#             plot_bgcolor="rgba(0,0,0,0)",
#             paper_bgcolor="rgba(0,0,0,0)",
#             margin=dict(l=20, r=20, t=20, b=20),
#             height=400,
#         )
#         st.plotly_chart(fig, use_container_width=True)
#         st.caption("Line thickness = volume shipped. Hover over a route for details.")

#         # ── Sensitivity analysis ──────────────────────────────────────────
#         st.subheader("3. Sensitivity analysis")
#         st.markdown(
#             "The **reduced cost** of a non-basic route tells you how much its unit cost "
#             "would need to decrease before it becomes worth using."
#         )

#         sens_rows = sensitivity_analysis(supply, demand, costs, result)
#         sens_df   = pd.DataFrame(sens_rows)

#         def highlight_status(row):
#             if row["Status"] == "Basic (used)":
#                 return ["background-color: #d4f1e4"] * len(row)
#             return [""] * len(row)

#         st.dataframe(sens_df.style.apply(highlight_status, axis=1), use_container_width=True)

#         # ── Shadow prices ─────────────────────────────────────────────────
#         st.subheader("4. Shadow prices")
#         st.markdown(
#             "A **shadow price** shows how much the total cost changes if supply or demand "
#             "at a node increases by one unit."
#         )

#         sp = result["shadow_prices"]
#         sp_df = pd.concat([
#             pd.DataFrame({
#                 "Node":         [f"Source {i+1}" for i in range(len(sp["supply"]))],
#                 "Type":         "Supply",
#                 "Shadow price": [round(v, 4) if v is not None else 0 for v in sp["supply"]],
#             }),
#             pd.DataFrame({
#                 "Node":         [f"Dest {j+1}" for j in range(len(sp["demand"]))],
#                 "Type":         "Demand",
#                 "Shadow price": [round(v, 4) if v is not None else 0 for v in sp["demand"]],
#             }),
#         ], ignore_index=True)
#         st.dataframe(sp_df, use_container_width=True)

#     else:
#         st.info("Enter your data above and click **Solve** to find the optimal solution.")


# # ─────────────────────────────────────────────
# # TAB 2 — What-if engine
# # ─────────────────────────────────────────────
# with tab2:
#     if "last_supply" not in st.session_state:
#         st.info("👈 Go to the **Solver** tab first, enter your data, and click **Solve**. Then come back here.")
#     else:
#         render_whatif(
#             st.session_state["last_supply"],
#             st.session_state["last_demand"],
#             st.session_state["last_costs"],
#         )





# app.py
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from solver import solve_transportation, sensitivity_analysis
from whatif import render_whatif

# --- Page config ---
st.set_page_config(
    page_title="Transportation Model Optimizer",
    page_icon="🚚",
    layout="wide",
)

st.title("Transportation Model Optimizer")
st.caption("Linear Programming with Sensitivity Analysis")

# ─────────────────────────────────────────────
# SIDEBAR — problem size inputs
# ─────────────────────────────────────────────
with st.sidebar:
    st.header("Problem setup")
    num_sources = st.number_input("Number of sources", min_value=2, max_value=50, value=3, step=1)
    num_dests   = st.number_input("Number of destinations", min_value=2, max_value=50, value=4, step=1)
    st.divider()
    st.info("Fill in the tables on the right, then click **Solve**.")

# ─────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────
tab1, tab2 = st.tabs(["🔢 Solver", "🔄 What-if analysis"])

with tab1:

    # ── Data entry ───────────────────────────────────────────────────────
    st.subheader("1. Enter problem data")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Supply (units available at each source)**")
        # Default supply for NovaPack (pre‑filled, but still editable)
        default_supply = [300, 400, 500]
        supply_vals = default_supply[:num_sources] if num_sources <= 3 else default_supply + [100]*(num_sources-3)
        supply_df = pd.DataFrame(
            {"Supply": supply_vals},
            index=[f"Source {i+1}" for i in range(num_sources)],
        )
        supply_input = st.data_editor(supply_df, use_container_width=True, key="supply")

    with col2:
        st.markdown("**Demand (units required at each destination)**")
        default_demand = [250, 350, 400, 200]
        demand_vals = default_demand[:num_dests] if num_dests <= 4 else default_demand + [100]*(num_dests-4)
        demand_df = pd.DataFrame(
            {"Demand": demand_vals},
            index=[f"Dest {j+1}" for j in range(num_dests)],
        )
        demand_input = st.data_editor(demand_df, use_container_width=True, key="demand")

    st.markdown("**Cost matrix (cost per unit shipped from source i to destination j)**")

    # -------------------------------------------------------------------
    # Generic default cost matrix (all ones) – type your own numbers
    # -------------------------------------------------------------------
    cost_data = {
        f"Dest {j+1}": [1] * num_sources
        for j in range(num_dests)
    }
    cost_df = pd.DataFrame(
        cost_data,
        index=[f"Source {i+1}" for i in range(num_sources)]
    )
    cost_input = st.data_editor(cost_df, use_container_width=True, key="costs")

    st.divider()

    # ── Solve button ─────────────────────────────────────────────────────
    if st.button("Solve", type="primary", use_container_width=True):

        supply = supply_input["Supply"].tolist()
        demand = demand_input["Demand"].tolist()
        costs  = cost_input.values.tolist()

        if any(v <= 0 for v in supply + demand):
            st.error("All supply and demand values must be greater than zero.")
            st.stop()

        if any(c < 0 for row in costs for c in row):
            st.error("Cost values cannot be negative.")
            st.stop()

        with st.spinner("Solving..."):
            result = solve_transportation(supply, demand, costs)

        if result["status"] != "Optimal":
            st.error("No optimal solution found. Please check your inputs.")
            st.stop()

        # Store in session state so what-if tab can access it
        st.session_state["last_supply"] = supply
        st.session_state["last_demand"] = demand
        st.session_state["last_costs"]  = costs
        st.session_state["last_result"] = result

        # ── Results ──────────────────────────────────────────────────────
        st.subheader("2. Results")
        st.success(f"✅ Optimal solution found — **Total cost: {result['total_cost']:,.2f}**")

        st.markdown("**Allocation matrix (units shipped)**")
        alloc_data = result["allocations"]
        # Display only the real (original) part of the allocation matrix
        real_alloc = [row[:len(demand)] for row in alloc_data[:len(supply)]]
        alloc_df = pd.DataFrame(
            real_alloc,
            index=[f"Source {i+1}" for i in range(len(supply))],
            columns=[f"Dest {j+1}" for j in range(len(demand))],
        )
        st.dataframe(
            alloc_df.style.highlight_between(left=0.01, right=1e9, color="#d4f1e4"),
            use_container_width=True,
        )

        # ── Network graph (original nodes only) ──────────────────────────
        st.markdown("**Route network (optimal allocations)**")

        num_orig_src = len(supply)
        num_orig_dst = len(demand)

        source_labels = [f"Source {i+1}" for i in range(num_orig_src)]
        dest_labels   = [f"Dest {j+1}"   for j in range(num_orig_dst)]
        node_labels   = source_labels + dest_labels
        node_x = [0.0] * num_orig_src + [1.0] * num_orig_dst
        node_y_src = [ (i + 0.5) / num_orig_src for i in range(num_orig_src) ]
        node_y_dst = [ (j + 0.5) / num_orig_dst for j in range(num_orig_dst) ]
        node_y = node_y_src + node_y_dst

        edge_traces = []
        annotations = []

        for i in range(num_orig_src):
            for j in range(num_orig_dst):
                units = alloc_data[i][j]
                if units and units > 0.01:
                    x0, y0 = node_x[i], node_y[i]
                    x1, y1 = node_x[num_orig_src + j], node_y[num_orig_src + j]
                    edge_traces.append(go.Scatter(
                        x=[x0, x1, None], y=[y0, y1, None],
                        mode="lines",
                        line=dict(width=max(1, units / max(supply) * 8), color="#1D9E75"),
                        hoverinfo="text",
                        text=f"Source {i+1} → Dest {j+1}: {units:.0f} units (cost/unit: {costs[i][j]})",
                        showlegend=False,
                    ))
                    annotations.append(dict(
                        x=(x0 + x1) / 2, y=(y0 + y1) / 2,
                        text=f"{units:.0f}",
                        showarrow=False,
                        font=dict(size=11, color="#0F6E56"),
                        bgcolor="rgba(255,255,255,0.7)",
                    ))

        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode="markers+text",
            marker=dict(
                size=60,
                color=["#185FA5"] * num_orig_src + ["#0F6E56"] * num_orig_dst,
                line=dict(width=2, color="white"),
            ),
            text=node_labels,
            textposition="middle center",
            textfont=dict(color="white", size=12),
            hoverinfo="text",
            hovertext=(
                [f"{l}<br>Supply: {supply[i]}" for i, l in enumerate(source_labels)]
                + [f"{l}<br>Demand: {demand[j]}" for j, l in enumerate(dest_labels)]
            ),
            showlegend=False,
        )

        fig = go.Figure(data=edge_traces + [node_trace])
        fig.update_layout(
            annotations=annotations,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.2, 1.2]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=20, r=20, t=20, b=20),
            height=500,
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Line thickness = volume shipped. Hover over a route for details.")

        # ── Sensitivity analysis ──────────────────────────────────────────
        st.subheader("3. Sensitivity analysis")
        st.markdown(
            "The **reduced cost** of a non-basic route tells you how much its unit cost "
            "would need to decrease before it becomes worth using."
        )

        sens_rows = sensitivity_analysis(supply, demand, costs, result)
        sens_df   = pd.DataFrame(sens_rows)

        def highlight_status(row):
            if row["Status"] == "Basic (used)":
                return ["background-color: #d4f1e4"] * len(row)
            return [""] * len(row)

        st.dataframe(sens_df.style.apply(highlight_status, axis=1), use_container_width=True)

        # ── Shadow prices ─────────────────────────────────────────────────
        st.subheader("4. Shadow prices")
        st.markdown(
            "A **shadow price** shows how much the total cost changes if supply or demand "
            "at a node increases by one unit."
        )

        sp = result["shadow_prices"]
        sp_df = pd.concat([
            pd.DataFrame({
                "Node":         [f"Source {i+1}" for i in range(len(sp["supply"]))],
                "Type":         "Supply",
                "Shadow price": [round(v, 4) if v is not None else 0 for v in sp["supply"]],
            }),
            pd.DataFrame({
                "Node":         [f"Dest {j+1}" for j in range(len(sp["demand"]))],
                "Type":         "Demand",
                "Shadow price": [round(v, 4) if v is not None else 0 for v in sp["demand"]],
            }),
        ], ignore_index=True)
        st.dataframe(sp_df, use_container_width=True)

    else:
        st.info("Enter your data above and click **Solve** to find the optimal solution.")


# ─────────────────────────────────────────────
# TAB 2 — What-if engine
# ─────────────────────────────────────────────
with tab2:
    if "last_supply" not in st.session_state:
        st.info("👈 Go to the **Solver** tab first, enter your data, and click **Solve**. Then come back here.")
    else:
        render_whatif(
            st.session_state["last_supply"],
            st.session_state["last_demand"],
            st.session_state["last_costs"],
        )