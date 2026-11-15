# signals.py
import pandas as pd
import os
import config
from datetime import datetime, timezone, timedelta
from forward_log import compute_signal_stats

try:
    from zoneinfo import ZoneInfo
    CT_TZ = ZoneInfo("America/Chicago")
except Exception:
    CT_TZ = timezone(timedelta(hours=-6))


def _format_ct_time(utc_str):
    try:
        dt = pd.to_datetime(utc_str, utc=True)
        return dt.astimezone(CT_TZ).strftime("%I:%M %p").lstrip("0") + " CT"
    except Exception:
        return "TBD"


def _build_record_summary_lines():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if not os.path.exists(graded_path):
        return []
    try:
        m = pd.read_csv(graded_path)
        if m.empty:
            return []
        stats = compute_signal_stats(m, "over_55_pct", "under_65_pct")
        if not stats:
            return []
        cw, cl, cp = stats["combined"]
        ow, ol, op = stats["o55"]
        uw, ul, up = stats["u65"]

        lines = [
            f"## 🏆 Live Forward Record ({stats['n_games']} Graded Games)",
            f"- **Combined High Confidence (>55%):** **{cw}-{cl} ({cp}%)**",
            f"- **Over 5.5 (>55%):** {ow}-{ol} ({op}%) | **Under 6.5 (>55%):** {uw}-{ul} ({up}%)",
        ]

        if "over_55_goalie_pct" in m.columns and m["over_55_goalie_pct"].notna().sum() > 0:
            g_df = m[m["over_55_goalie_pct"].notna()]
            gs = compute_signal_stats(g_df, "over_55_goalie_pct", "under_65_goalie_pct")
            if gs:
                gw, gl, gp = gs["combined"]
                lines.append(f"- **Goalie-Adjusted Live ({gs['n_games']} games):** **{gw}-{gl} ({gp}%)**")

        # Latest slate mini-recap
        latest_date = str(m["game_date"].max())
        recap = m[m["game_date"].astype(str) == latest_date]
        if not recap.empty:
            rw, rl = 0, 0
            for _, r in recap.iterrows():
                act = float(r["actual_total_goals"])
                o55_v = float(r["over_55_goalie_pct"]) if pd.notna(r.get("over_55_goalie_pct")) else float(r["over_55_pct"])
                u65_v = float(r["under_65_goalie_pct"]) if pd.notna(r.get("under_65_goalie_pct")) else float(r["under_65_pct"])
                if o55_v > 0.55:
                    if act > 5.5: rw += 1
                    else: rl += 1
                if u65_v > 0.55:
                    if act < 6.5: rw += 1
                    else: rl += 1
            rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
            lines.append(f"- **Latest Graded Slate ({latest_date}):** **{rw}-{rl} ({rpct}%)** *(see [Forward Scorecard](reports/forward_scorecard.md) for game-by-game)*")

        lines.append("")
        return lines
    except Exception:
        return []


def generate_signals_report():
    try:
        proj_path = os.path.join(config.DATA_DIR, "projections.csv")
        if not os.path.exists(proj_path):
            return {"status": "YELLOW", "error": "No projections.csv found."}

        df = pd.read_csv(proj_path, dtype={"game_id": str})
        if df.empty:
            return {"status": "YELLOW", "error": "projections.csv is empty."}

        # Merge start times from schedule.csv
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path, dtype={"game_id": str})
            df = df.merge(sched[["game_id", "start_time_utc"]].drop_duplicates("game_id"), on="game_id", how="left")
            df["puck_drop_ct"] = df["start_time_utc"].apply(_format_ct_time)
        else:
            df["puck_drop_ct"] = "TBD"

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime("%Y-%m-%d")
        now_ct = datetime.now(timezone.utc).astimezone(CT_TZ).strftime("%b %d, %I:%M %p").lstrip("0") + " CT"

        df = df[df["date"] == today].copy()

        # Goalie sync diagnostic
        source_path = os.path.join(config.DATA_DIR, "goalie_source.txt")
        goalie_source_msg = "🟡 Empirical Baseline Seed"
        if os.path.exists(source_path):
            with open(source_path, "r", encoding="utf-8") as sf:
                goalie_source_msg = sf.read().strip()

        record_lines = _build_record_summary_lines()

        if df.empty:
            report_lines = [
                f"# 🏒 NHL Totals Dashboard ({today})",
                f"*Updated: {now_ct} | Goalie Feed: {goalie_source_msg}*",
                "",
            ] + record_lines + [f"*No games scheduled for {today}.*", ""]
            report = "\n".join(report_lines)
        else:
            def is_fully_confirmed(r):
                a_stat = str(r["away_goalie"]).upper()
                h_stat = str(r["home_goalie"]).upper()
                return ("CONFIRMED" in a_stat or "PROJECTED" in a_stat) and (
                    "CONFIRMED" in h_stat or "PROJECTED" in h_stat
                )

            df["both_confirmed"] = df.apply(is_fully_confirmed, axis=1)
            df["active_o55"] = df.get("over_55_goalie_pct", df["over_55_pct"])
            df["active_u65"] = df.get("under_65_goalie_pct", df["under_65_pct"])
            df["active_fair"] = df.get("fair_total_goalie", df["fair_total"])

            report = [
                f"# 🏒 NHL Totals Signals: {today}",
                f"*Updated: {now_ct} | Goalie Feed: {goalie_source_msg}*",
                "",
            ] + record_lines + ["---", ""]

            # --- 1. GOALIE TRAP & SHIFT ALERTS ---
            report.append("## 🚨 GOALIE TRAP & IMPACT ALERTS")
            trap_alerts = []
            for _, r in df.iterrows():
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = r["fair_total"]
                g_fair = r["active_fair"]
                if r["both_confirmed"]:
                    if r["over_55_pct"] > 0.55 and net_delta >= 0.35:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED OVER TRAP: {r['away']} @ {r['home']}** ({r['puck_drop_ct']})\n"
                            f"  - *Base xG liked Over 5.5 ({round(r['over_55_pct']*100, 1)}%)*, but confirmed goalies provide **-{abs(net_delta):.2f} goal suppression**.\n"
                            f"  - Active Total drops from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Over 5.5 drops to {round(r['active_o55']*100, 1)}%)*."
                        )
                    elif r["under_65_pct"] > 0.55 and net_delta <= -0.35:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED UNDER VULNERABILITY: {r['away']} @ {r['home']}** ({r['puck_drop_ct']})\n"
                            f"  - *Base xG liked Under 6.5 ({round(r['under_65_pct']*100, 1)}%)*, but backups leak **+{abs(net_delta):.2f} extra goals**.\n"
                            f"  - Active Total jumps from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Under 6.5 drops to {round(r['active_u65']*100, 1)}%)*."
                        )
                    elif r["over_55_pct"] > 0.55 and net_delta <= -0.25:
                        trap_alerts.append(
                            f"- 🔥 **CONFIRMED GREEN LIGHT OVER: {r['away']} @ {r['home']}** ({r['puck_drop_ct']})\n"
                            f"  - High chance-creation boosted by backup netminders (**+{abs(net_delta):.2f} goals**).\n"
                            f"  - Active Total: **{g_fair}** | Over 5.5: **{round(r['active_o55']*100, 1)}%**"
                        )

            if trap_alerts:
                report.extend(trap_alerts)
            else:
                report.append("*No extreme goalie traps detected among confirmed starters.*")

            # --- 2. VERIFIED SIGNALS (SORTED BY HIGHEST PROBABILITY) ---
            report.append("\n## 🔒 VERIFIED SIGNALS (Sorted Highest % First)")
            conf_df = df[df["both_confirmed"]].copy()

            c_o55 = conf_df[conf_df["active_o55"] > 0.55].sort_values("active_o55", ascending=False)
            c_u65 = conf_df[conf_df["active_u65"] > 0.55].sort_values("active_u65", ascending=False)
            needle_ids = set(c_o55["game_id"]).intersection(set(c_u65["game_id"]))

            if c_o55.empty and c_u65.empty:
                report.append("*No games currently have both starters confirmed. Check back closer to puck drop.*")
            else:
                if not c_o55.empty:
                    report.append("### 📈 Verified Over 5.5")
                    for _, r in c_o55.iterrows():
                        pct = round(r["active_o55"] * 100, 1)
                        badge = " 🎯 *(6-Goal Window)*" if r["game_id"] in needle_ids else ""
                        report.append(f"- **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Over 5.5: **{pct}%**{badge}")
                if not c_u65.empty:
                    report.append("### 📉 Verified Under 6.5")
                    for _, r in c_u65.iterrows():
                        pct = round(r["active_u65"] * 100, 1)
                        badge = " 🎯 *(6-Goal Window)*" if r["game_id"] in needle_ids else ""
                        report.append(f"- **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Under 6.5: **{pct}%**{badge}")

            # --- 3. GOALIE MATCHUP & IMPACT TABLE ---
            report.append("\n## 🥅 GOALIE MATCHUP & IMPACT BREAKDOWN")
            report.append("| Time | Matchup | Away Goalie (GSAx) | Home Goalie (GSAx) | Net Impact | Base $\\rightarrow$ Active | Status |")
            report.append("|:---|:---|:---|:---|:---:|:---:|:---:|")

            for _, r in df.iterrows():
                a_gsax = float(r.get("away_gsax", 0.0))
                h_gsax = float(r.get("home_gsax", 0.0))
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = r["fair_total"]
                g_fair = r["active_fair"]

                a_str = f"{r['away_goalie']} ({a_gsax:+.2f})"
                h_str = f"{r['home_goalie']} ({h_gsax:+.2f})"
                delta_str = f"{-net_delta:+.2f}" if net_delta != 0 else "0.00"
                status_icon = "🔒 VERIFIED" if r["both_confirmed"] else "⏳ PENDING"

                report.append(f"| {r['puck_drop_ct']} | **{r['away']} @ {r['home']}** | {a_str} | {h_str} | {delta_str} | {xg_fair} $\\rightarrow$ **{g_fair}** | {status_icon} |")

            # --- 4. PRELIMINARY SIGNALS (PENDING CONFIRMATION) ---
            unconf_df = df[~df["both_confirmed"]].copy()
            p_o55 = unconf_df[unconf_df["over_55_pct"] > 0.55].sort_values("over_55_pct", ascending=False)
            p_u65 = unconf_df[unconf_df["under_65_pct"] > 0.55].sort_values("under_65_pct", ascending=False)

            if not p_o55.empty or not p_u65.empty:
                report.append("\n## ⏳ PRELIMINARY SIGNALS (Pending Goalie Confirmation)")
                for _, r in p_o55.iterrows():
                    report.append(f"- 📈 *Over 5.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(r['over_55_pct']*100, 1)}%**) | {r['away_goalie']} vs {r['home_goalie']}")
                for _, r in p_u65.iterrows():
                    report.append(f"- 📉 *Under 6.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(r['under_65_pct']*100, 1)}%**) | {r['away_goalie']} vs {r['home_goalie']}")

            report = "\n".join(report)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "daily_signals.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report)

        # Write mobile front-page dashboard straight to README.md
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(report)

        return {"status": "GREEN", "error": ""}

    except Exception as e:
        return {"status": "RED", "error": str(e)}


if __name__ == "__main__":
    print(generate_signals_report())
