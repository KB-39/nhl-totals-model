# signals.py
import pandas as pd
import os
import config
from datetime import datetime, timezone, timedelta
from forward_log import compute_signal_stats, compute_tier_breakdown, compute_rolling_stats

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


def _tier_badge(prob):
    if prob >= 0.60:
        return "🔥🔥"
    elif prob >= 0.575:
        return "⚡"
    return "✅"


def _format_goalie_cell(goalie_str, gsax):
    s = str(goalie_str)
    if "(" in s:
        name = s.split("(")[0].strip()
        status = s.split("(")[1].replace(")", "").strip().upper()
    else:
        name, status = s.strip(), "UNKNOWN"

    if status == "CONFIRMED":
        dot = "🟢"
    elif status == "PROJECTED":
        dot = "🟡"
    else:
        dot = "⚪"

    return f"{dot} {name} ({gsax:+.2f})"


def _get_b2b_teams(today_str):
    """Finds teams that played yesterday from schedule.csv or historical_games.csv."""
    b2b = set()
    try:
        yesterday = (datetime.strptime(today_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path)
            sched["gd"] = pd.to_datetime(sched["game_date"], errors="coerce").dt.strftime("%Y-%m-%d")
            yest = sched[sched["gd"] == yesterday]
            b2b.update(yest["away_team"].dropna().astype(str))
            b2b.update(yest["home_team"].dropna().astype(str))
    except Exception:
        pass
    return b2b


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
            f"- **All-Time (>55%):** **{cw}-{cl} ({cp}%)** *(Over 5.5: {ow}-{ol} {op}% | Under 6.5: {uw}-{ul} {up}%)*",
        ]

        r7 = compute_rolling_stats(m, days=7)
        if r7 and r7.get("combined"):
            rw, rl, rp = r7["combined"]
            lines.append(f"- **Last 7 Days (>55%):** **{rw}-{rl} ({rp}%)**")

        if "over_55_goalie_pct" in m.columns and m["over_55_goalie_pct"].notna().sum() > 0:
            g_df = m[m["over_55_goalie_pct"].notna()]
            gs = compute_signal_stats(g_df, "over_55_goalie_pct", "under_65_goalie_pct")
            if gs:
                gw, gl, gp = gs["combined"]
                lines.append(f"- **Goalie-Adjusted Live ({gs['n_games']} games):** **{gw}-{gl} ({gp}%)**")

        # Signal Strength Tier Table
        tiers = compute_tier_breakdown(m, "over_55_pct", "under_65_pct")
        if tiers:
            lines += [
                "",
                "| Signal Strength Tier | Record | Win % | Expected % |",
                "|:---|:---:|:---:|:---:|",
            ]
            for t in tiers:
                lines.append(f"| {t['label']} | {t['w']}-{t['l']} | **{t['win_pct']}%** | {t['exp_pct']}% |")

        # Collapsible Latest Slate Breakdown
        latest_date = str(m["game_date"].max())
        recap = m[m["game_date"].astype(str) == latest_date]
        if not recap.empty:
            rw, rl = 0, 0
            recap_bullets = []
            for _, r in recap.iterrows():
                act = float(r["actual_total_goals"])
                o55_v = float(r["over_55_goalie_pct"]) if pd.notna(r.get("over_55_goalie_pct")) else float(r["over_55_pct"])
                u65_v = float(r["under_65_goalie_pct"]) if pd.notna(r.get("under_65_goalie_pct")) else float(r["under_65_pct"])
                fair_v = float(r["fair_total_goalie"]) if pd.notna(r.get("fair_total_goalie")) else float(r["fair_total"])
                sigs = []
                if o55_v > 0.55:
                    hit = act > 5.5
                    if hit: rw += 1
                    else: rl += 1
                    sigs.append(f"O5.5 ({round(o55_v*100,1)}%) {'✅' if hit else '❌'}")
                if u65_v > 0.55:
                    hit = act < 6.5
                    if hit: rw += 1
                    else: rl += 1
                    sigs.append(f"U6.5 ({round(u65_v*100,1)}%) {'✅' if hit else '❌'}")
                sig_txt = " | ".join(sigs) if sigs else "No >55% signal"
                recap_bullets.append(f"- **{r['away_team']} @ {r['home_team']}** | Fair: {fair_v:.2f} | Final: **{int(act)}** | {sig_txt}")

            rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
            lines += [
                "",
                "<details>",
                f"<summary>📅 Latest Slate ({latest_date}): <strong>{rw}-{rl} ({rpct}%)</strong> — Tap to expand games</summary>",
                "",
            ] + recap_bullets + ["", "</details>"]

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

        b2b_teams = _get_b2b_teams(today)
        df = df[df["date"] == today].copy()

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

            def b2b_note(r):
                tags = []
                if str(r["away"]) in b2b_teams:
                    tags.append(f"{r['away']} B2B")
                if str(r["home"]) in b2b_teams:
                    tags.append(f"{r['home']} B2B")
                return f" *(🔋 {', '.join(tags)})*" if tags else ""

            df["both_confirmed"] = df.apply(is_fully_confirmed, axis=1)
            df["active_o55"] = df.get("over_55_goalie_pct", df["over_55_pct"])
            df["active_u65"] = df.get("under_65_goalie_pct", df["under_65_pct"])
            df["active_fair"] = df.get("fair_total_goalie", df["fair_total"])
            df["b2b_tag"] = df.apply(b2b_note, axis=1)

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
                            f"- 🛑 **CONFIRMED OVER TRAP: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG liked Over 5.5 ({round(r['over_55_pct']*100, 1)}%)*, but confirmed goalies provide **-{abs(net_delta):.2f} goal suppression**.\n"
                            f"  - Active Total drops from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Over 5.5 drops to {round(r['active_o55']*100, 1)}%)*."
                        )
                    elif r["under_65_pct"] > 0.55 and net_delta <= -0.35:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED UNDER VULNERABILITY: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG liked Under 6.5 ({round(r['under_65_pct']*100, 1)}%)*, but backups leak **+{abs(net_delta):.2f} extra goals**.\n"
                            f"  - Active Total jumps from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Under 6.5 drops to {round(r['active_u65']*100, 1)}%)*."
                        )
                    elif r["over_55_pct"] > 0.55 and net_delta <= -0.25:
                        trap_alerts.append(
                            f"- 🔥 **CONFIRMED GREEN LIGHT OVER: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - High chance-creation boosted by backup netminders (**+{abs(net_delta):.2f} goals**).\n"
                            f"  - Active Total: **{g_fair}** | Over 5.5: **{round(r['active_o55']*100, 1)}%**"
                        )

            if trap_alerts:
                report.extend(trap_alerts)
            else:
                report.append("*No extreme goalie traps detected among confirmed starters.*")

            # --- 2. VERIFIED SIGNALS (SORTED BY TIER & PROBABILITY) ---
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
                        prob = float(r["active_o55"])
                        badge = _tier_badge(prob)
                        nt = " 🎯 *(6-Goal Window)*" if r["game_id"] in needle_ids else ""
                        report.append(f"- {badge} **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Over 5.5: **{round(prob*100, 1)}%**{nt}{r['b2b_tag']}")
                if not c_u65.empty:
                    report.append("### 📉 Verified Under 6.5")
                    for _, r in c_u65.iterrows():
                        prob = float(r["active_u65"])
                        badge = _tier_badge(prob)
                        nt = " 🎯 *(6-Goal Window)*" if r["game_id"] in needle_ids else ""
                        report.append(f"- {badge} **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Under 6.5: **{round(prob*100, 1)}%**{nt}{r['b2b_tag']}")

            # --- 3. MOBILE GOALIE MATCHUP & IMPACT TABLE ---
            report.append("\n## 🥅 GOALIE MATCHUP & IMPACT BREAKDOWN")
            report.append("| Time | Matchup | Away Goalie | Home Goalie | Impact | Total | Status |")
            report.append("|:---|:---|:---|:---|:---:|:---:|:---:|")

            for _, r in df.iterrows():
                a_gsax = float(r.get("away_gsax", 0.0))
                h_gsax = float(r.get("home_gsax", 0.0))
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = r["fair_total"]
                g_fair = r["active_fair"]

                a_str = _format_goalie_cell(r["away_goalie"], a_gsax)
                h_str = _format_goalie_cell(r["home_goalie"], h_gsax)

                if net_delta >= 0.20:
                    delta_str = f"🧊 {-net_delta:+.2f}"
                elif net_delta <= -0.15:
                    delta_str = f"🔥 {-net_delta:+.2f}"
                elif net_delta != 0:
                    delta_str = f"{-net_delta:+.2f}"
                else:
                    delta_str = "➖ 0.00"

                status_icon = "🔒" if r["both_confirmed"] else "⏳"
                match_label = f"**{r['away']} @ {r['home']}**" + (" 🔋" if r["b2b_tag"] else "")

                report.append(f"| {r['puck_drop_ct']} | {match_label} | {a_str} | {h_str} | {delta_str} | {xg_fair} $\\rightarrow$ **{g_fair}** | {status_icon} |")

            # --- 4. PRELIMINARY SIGNALS (PENDING CONFIRMATION) ---
            unconf_df = df[~df["both_confirmed"]].copy()
            p_o55 = unconf_df[unconf_df["over_55_pct"] > 0.55].sort_values("over_55_pct", ascending=False)
            p_u65 = unconf_df[unconf_df["under_65_pct"] > 0.55].sort_values("under_65_pct", ascending=False)

            if not p_o55.empty or not p_u65.empty:
                report.append("\n## ⏳ PRELIMINARY SIGNALS (Pending Goalie Confirmation)")
                for _, r in p_o55.iterrows():
                    prob = float(r["over_55_pct"])
                    badge = _tier_badge(prob)
                    report.append(f"- {badge} *Over 5.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(prob*100, 1)}%**) | {_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs {_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}")
                for _, r in p_u65.iterrows():
                    prob = float(r["under_65_pct"])
                    badge = _tier_badge(prob)
                    report.append(f"- {badge} *Under 6.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(prob*100, 1)}%**) | {_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs {_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}")

            # --- 5. COMPACT MOBILE LEGEND ---
            report += [
                "",
                "---",
                "*Legend: 🔥🔥 60.0%+ | ⚡ 57.5–59.9% | ✅ 55.0–57.4% | 🎯 6-Goal Window | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🧊 Goalie Suppression | 🔥 Goalie Boost | 🔋 Back-to-Back*",
                ""
            ]

            report = "\n".join(report)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "daily_signals.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report)

        with open("README.md", "w", encoding="utf-8") as f:
            f.write(report)

        return {"status": "GREEN", "error": ""}

    except Exception as e:
        return {"status": "RED", "error": str(e)}


if __name__ == "__main__":
    print(generate_signals_report())
