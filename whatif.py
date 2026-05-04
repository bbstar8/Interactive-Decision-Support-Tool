# whatif.py
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from solver import solve_transportation


def nwcm_total_cost(supply, demand, costs):
    """
    North‑West Corner Method – purely heuristic, ignores costs.
    Returns total transportation cost.
    """
    s = supply.copy()
    d = demand.copy()
    total = 0.0
    i, j = 0, 0
    while i < len(s) and j < len(d):
        alloc = min(s[i], d[j])
        total += alloc * costs[i][j]
        s[i] -= alloc
        d[j] -= alloc
        if s[i] == 0:
            i += 1
        if d[j] == 0:
            j += 1
    return total


def vam_total_cost(supply, demand, costs):
    """
    Vogel's Approximation Method – heuristic using penalty costs.
    Returns total transportation cost.
    """
    s = supply.copy()
    d = demand.copy()
    n = len(s)
    m = len(d)
    total = 0.0

    remaining_sources = set(range(n))
    remaining_dests = set(range(m))

    while remaining_sources and remaining_dests:
        # Calculate row penalties
        row_penalties = {}
        for i in remaining_sources:
            row_costs = [(costs[i][j], j) for j in remaining_dests]
            row_costs.sort()
            if len(row_costs) >= 2:
                row_penalties[i] = row_costs[1][0] - row_costs[0][0]
            else:
                row_penalties[i] = 0

        # Calculate column penalties
        col_penalties = {}
        for j in remaining_dests:
            col_costs = [(costs[i][j], i) for i in remaining_sources]
            col_costs.sort()
            if len(col_costs) >= 2:
                col_penalties[j] = col_costs[1][0] - col_costs[0][0]
            else:
                col_penalties[j] = 0

        # Find maximum penalty (row or column)
        max_penalty = -1
        is_row = True
        idx = -1
        for i, p in row_penalties.items():
            if p > max_penalty:
                max_penalty = p
                idx = i
                is_row = True
        for j, p in col_penalties.items():
            if p > max_penalty:
                max_penalty = p
                idx = j
                is_row = False

        if is_row:
            i = idx
            # Find cheapest destination in this row among remaining
            min_cost = float('inf')
            best_j = -1
            for j in remaining_dests:
                if costs[i][j] < min_cost:
                    min_cost = costs[i][j]
                    best_j = j
            j = best_j
        else:
            j = idx
            min_cost = float('inf')
            best_i = -1
            for i in remaining_sources:
                if costs[i][j] < min_cost:
                    min_cost = costs[i][j]
                    best_i = i
            i = best_i

        alloc = min(s[i], d[j])
        total += alloc * costs[i][j]
        s[i] -= alloc
        d[j] -= alloc
        if s[i] == 0:
            remaining_sources.remove(i)
        if d[j] == 0:
            remaining_dests.remove(j)

    return total


def render_whatif(supply, demand, costs):
    st.header("🔄 What‑If Analysis")

    if "last_result" not in st.session_state:
        st.error("No baseline solution found. Please go to the Solver tab and click Solve first.")
        return

    original_result = st.session_state["last_result"]
    num_src = len(supply)
    num_dest = len(demand)

    # =========================================================================
    #  Nigeria Fuel Subsidy Removal Simulation
    # =========================================================================
    with st.expander("🇳🇬 Nigeria Fuel Subsidy Removal Simulation", expanded=True):
        st.markdown(
            """
            ##### How it works
            The costs you entered in the Solver tab are treated as **post‑subsidy**
            (April 2026, petrol > ₦1,300/litre).  
            
            """
        )

        # 1. Recover pre‑subsidy costs from the entered post‑subsidy costs
        pre_subsidy_costs = [[c / 5.5 for c in row] for row in costs]

        # 2. Slider: multiplier applied to the pre‑subsidy baseline
        multiplier = st.slider(
            "Fuel price multiplier (relative to pre‑subsidy, ₦238/litre)",
            min_value=1.0,
            max_value=7.0,
            value=1.0,
            step=0.5,
            format="%.1f×",
            key="subsidy_slider",
            help="1.0 = pre‑subsidy (May 2023)  |  5.5 = current reality (April 2026)  |  7.0 = future escalation",
        )

        # 3. Scale the pre‑subsidy costs by the multiplier
        scaled_costs = [[c * multiplier for c in row] for row in pre_subsidy_costs]

        nwcm_cost = nwcm_total_cost(supply, demand, scaled_costs)
        vam_cost = vam_total_cost(supply, demand, scaled_costs)
        res_opt = solve_transportation(supply, demand, scaled_costs)

        if res_opt["status"] == "Optimal":
            opt_cost = res_opt["total_cost"]
            saving_nwcm = nwcm_cost - opt_cost
            saving_vam = vam_cost - opt_cost

            # ---- Annotate the current multiplier ----
            if multiplier == 5.5:
                st.info("📌 **5.5× is the current April 2026 reality** (petrol > ₦1,300/litre).")
            elif multiplier == 1.0:
                st.info("📌 **1.0× is the pre‑subsidy baseline** (petrol ~ ₦238/litre, May 2023).")

            # ---- Metrics ----
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Unoptimized (NWCM)", f"₦{nwcm_cost:,.2f}")
            col2.metric("VAM Heuristic", f"₦{vam_cost:,.2f}")
            col3.metric("Optimal (PuLP)", f"₦{opt_cost:,.2f}")
            col4.metric("Saving vs NWCM", f"₦{saving_nwcm:,.2f}",
                        delta=f"{saving_nwcm/nwcm_cost*100:.1f}%")

            # ---- Dynamic bar chart ----
            fig = go.Figure(data=[
                go.Bar(name="Unoptimized (NWCM)", x=["Current Multiplier"], y=[nwcm_cost],
                       marker_color="#D9534F"),
                go.Bar(name="VAM Heuristic", x=["Current Multiplier"], y=[vam_cost],
                       marker_color="#F0AD4E"),
                go.Bar(name="Optimal", x=["Current Multiplier"], y=[opt_cost],
                       marker_color="#1D9E75"),
            ])
            fig.add_annotation(
                x="Current Multiplier", y=(nwcm_cost + opt_cost) / 2,
                text=f"Save ₦{saving_nwcm:,.0f}",
                showarrow=False,
                font=dict(color="black", size=13, family="Arial Black"),
            )
            fig.update_layout(
                yaxis_title="Total Distribution Cost (₦)",
                barmode="group",
                height=400,
                margin=dict(l=20, r=20, t=20, b=20),
            )
            st.plotly_chart(fig, use_container_width=True)

            # ---- Route allocation table ----
            with st.expander("📋 Route allocations at this multiplier", expanded=False):
                allocs = res_opt["allocations"]
                real_allocs = [row[:num_dest] for row in allocs[:num_src]]
                alloc_df = pd.DataFrame(
                    real_allocs,
                    index=[f"S{i+1}" for i in range(num_src)],
                    columns=[f"D{j+1}" for j in range(num_dest)],
                )
                st.dataframe(alloc_df, use_container_width=True)

        else:
            st.error("Optimization failed for this multiplier.")

        # ---- Trend chart (pre‑computed for context) ----
        st.subheader("📈 Trend Across All Multipliers")
        multipliers_all = [1.0, 2.0, 3.5, 5.5, 7.0]
        nwcm_all = []
        vam_all = []
        opt_all = []
        for m in multipliers_all:
            sc = [[c * m for c in row] for row in pre_subsidy_costs]
            nwcm_all.append(nwcm_total_cost(supply, demand, sc))
            vam_all.append(vam_total_cost(supply, demand, sc))
            r = solve_transportation(supply, demand, sc)
            opt_all.append(r["total_cost"] if r["status"] == "Optimal" else None)

        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=multipliers_all, y=nwcm_all, mode="lines+markers",
            name="Unoptimized (NWCM)", line=dict(color="#D9534F", width=2)
        ))
        fig2.add_trace(go.Scatter(
            x=multipliers_all, y=vam_all, mode="lines+markers",
            name="VAM Heuristic", line=dict(color="#F0AD4E", width=2, dash="dot")
        ))
        fig2.add_trace(go.Scatter(
            x=multipliers_all, y=opt_all, mode="lines+markers",
            name="Optimized", line=dict(color="#1D9E75", width=2)
        ))

        fig2.update_layout(
            xaxis_title="Fuel Price Multiplier (relative to pre‑subsidy)",
            yaxis_title="Total Cost (₦)",
            height=350,
            margin=dict(l=20, r=20, t=20, b=20),
        )
        st.plotly_chart(fig2, use_container_width=True)



