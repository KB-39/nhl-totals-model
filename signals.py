# signals.py
import pandas as pd
import os
import config
from datetime import datetime, timezone, timedelta
from forward_log import (
    compute_signal_stats,
    compute_directional_stats,
    compute_tier_breakdown,
    compute_rolling_stats,
    compute_streak_and_last_n,
    compute_trap_stats,
)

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


def _compact_score(exp_str):
    try:
        parts = str(exp_str).split(" - ")
        a_val = float(parts[0].strip().split()[-1])
        h_val = float(parts[1].strip().split()[-1])
        return f"{a_val:.1f}–{h_val:.1f}"
    except Exception:
        return "-"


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


def _get_b2b_teams(target_date_str):
    b2b = set()
    try:
        yesterday = (datetime.strptime(target_date_str, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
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
            f"- **All-Time Pure xG (>55%):** **{cw}-{cl} ({cp}%)** *(Over 5.5: {ow}-{ol} {op}% | Under 6.5: {uw}-{ul} {up}%)*",
        ]

        dir_stats = compute_directional_stats(m, "over_55_pct", "under_65_pct")
        if dir_stats:
            dw, dl, dp = dir_stats["combined"]
            dow, dol = dir_stats["o"]
            duw, dul = dir_stats["u"]
            lines.append(f"- **Pure Directional (No Toss-Ups):** **{dw}-{dl} ({dp}%)** *(Over: {dow}-{dol} | Under: {duw}-{dul})*")

        r7 = compute_rolling_stats(m, days=7)
        streak_info = compute_streak_and_last_n(m, n=10)
        momentum_parts = []
        if r7 and r7.get("combined"):
            rw, rl, rp = r7["combined"]
            momentum_parts.append(f"**Last 7 Days:** {rw}-{rl} ({rp}%)")
        if streak_info:
            lnw, lnl, lnp, lnn = streak_info["last_n"]
            momentum_parts.append(f"**Last {lnn}:** {lnw}-{lnl} ({lnp}%)")
            momentum_parts.append(f"**Streak:** {streak_info['streak']}")
        if momentum_parts:
            lines.append("- " + " | ".join(momentum_parts))

        if "goalies_verified" in m.columns:
            g_df = m[m["goalies_verified"].astype(str).str.lower() == "true"]
            if not g_df.empty:
                gs = compute_signal_stats(g_df, "over_55_goalie_pct", "under_65_goalie_pct")
                if gs:
                    gw, gl, gp = gs["combined"]
                    trap_txt = ""
                    ts = compute_trap_stats(g_df)
                    if ts:
                        ots, ott = ts["over_traps"]
                        bwon, btot = ts["boosts"]
                        t_parts = []
                        if ott > 0:
                            t_parts.append(f"Traps Defused: {ots}/{ott}")
                        if btot > 0:
                            t_parts.append(f"Boosts Won: {bwon}/{btot}")
                        if t_parts:
                            trap_txt = " *(" + " | ".join(t_parts) + ")*"
                    lines.append(f"- **Verified Goalie-Adjusted ({gs['n_games']} games):** **{gw}-{gl} ({gp}%)**{trap_txt}")

        tiers = compute_tier_breakdown(m, "over_55_pct", "under_65_pct")
        if tiers:
            lines += [
                "",
                "| Signal Strength Tier (Pure xG) | Record | Win % | Expected % |",
                "|:---|:---:|:---:|:---:|",
            ]
            for t in tiers:
                lines.append(f"| {t['label']} | {t['w']}-{t['l']} | **{t['win_pct']}%** | {t['exp_pct']}% |")

        latest_date = str(m["game_date"].max())
        recap = m[m["game_date"].astype(str) == latest_date]
        if not recap.empty:
            rw, rl = 0, 0
            recap_bullets = []
            for _, r in recap.iterrows():
                act = float(r["actual_total_goals"])
                o55_v = float(r["over_55_pct"])
                u65_v = float(r["under_65_pct"])
                fair_v = float(r["fair_total"])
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

                g_note = ""
                if str(r.get("goalies_verified", "")).lower() == "true":
                    gf = float(r["fair_total_goalie"])
                    if abs(gf - fair_v) >= 0.05:
                        g_note = f" *(🔒 Goalie Adj: {gf:.2f})*"
                recap_bullets.append(f"- **{r['away_team']} @ {r['home_team']}** | Base: {fair_v:.2f}{g_note} | Final: **{int(act)}** | {sig_txt}")

            rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
            lines += [
                "",
                "<details>",
                f"<summary>📅 Latest Slate ({latest_date} Pure xG): <strong>{rw}-{rl} ({rpct}%)</strong> — Tap to expand</summary>",
                "",
            ] + recap_bullets + ["", "</details>"]

        lines.append("")
        return lines
    except Exception:
        return []


def _build_tomorrow_lookahead(df_all, tomorrow_str):
    df_tom = df_all[df_all["date"] == tomorrow_str].copy()
    if df_tom.empty:
        return []

    b2b_tom = _get_b2b_teams(tomorrow_str)
    lines = [
        "",
        "<details>",
        f"<summary>🔮 Tomorrow's Early Lookahead ({tomorrow_str} — {len(df_tom)} Games) — Tap to expand</summary>",
        "",
        "*Early pure xG baseline (before tomorrow's goalie news):*",
        "",
    ]

    leans = []
    neutral = []
    for _, r in df_tom.iterrows():
        o55 = float(r["over_55_pct"])
        u65 = float(r["under_65_pct"])
        b2b_tags = []
        if str(r["away"]) in b2b_tom:
            b2b_tags.append(f"{r['away']} B2B")
        if str(r["home"]) in b2b_tom:
            b2b_tags.append(f"{r['home']} B2B")
        b2b_str = f" *(🔋 {', '.join(b2b_tags)})*" if b2b_tags else ""
        exp_sc = r.get("expected_score", "")
        sc_str = f" | Proj: {exp_sc}" if exp_sc else ""

        if o55 > 0.55 and u65 <= 0.55:
            leans.append((o55, f"- {_tier_badge(o55)} *Over 5.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(o55*100,1)}%**){sc_str}{b2b_str}"))
        elif u65 > 0.55 and o55 <= 0.55:
            leans.append((u65, f"- {_tier_badge(u65)} *Under 6.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(u65*100,1)}%**){sc_str}{b2b_str}"))
        else:
            neutral.append(f"{r['away']} @ {r['home']} ({r['fair_total']})")

    leans.sort(key=lambda x: x[0], reverse=True)
    for _, txt in leans:
        lines.append(txt)
    if neutral:
        lines.append(f"- *Middle Toss-Ups (6.05–6.23):* {', '.join(neutral)}")

    lines += ["", "</details>"]
    return lines


def generate_signals_report():
    try:
        proj_path = os.path.join(config.DATA_DIR, "projections.csv")
        if not os.path.exists(proj_path):
            return {"status": "YELLOW", "error": "No projections.csv found."}

        df_all = pd.read_csv(proj_path, dtype={"game_id": str})
        if df_all.empty:
            return {"status": "YELLOW", "error": "projections.csv is empty."}

        sched_path = os.path.join(config.DATA_DIR, "schedule.csv")
        if os.path.exists(sched_path):
            sched = pd.read_csv(sched_path, dtype={"game_id": str})
            df_all = df_all.merge(
                sched[["game_id", "start_time_utc"]].drop_duplicates("game_id"),
                on="game_id", how="left"
            )
            df_all["puck_drop_ct"] = df_all["start_time_utc"].apply(_format_ct_time)
        else:
            df_all["puck_drop_ct"] = "TBD"

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime("%Y-%m-%d")
        tomorrow = (us_now + timedelta(days=1)).strftime("%Y-%m-%d")
        now_ct = datetime.now(timezone.utc).astimezone(CT_TZ).strftime("%b %d, %I:%M %p").lstrip("0") + " CT"

        b2b_teams = _get_b2b_teams(today)
        df = df_all[df_all["date"] == today].copy()

        source_path = os.path.join(config.DATA_DIR, "goalie_source.txt")
        goalie_source_msg = "🟡 Empirical Baseline Seed"
        if os.path.exists(source_path):
            with open(source_path, "r", encoding="utf-8") as sf:
                goalie_source_msg = sf.read().strip()

        record_lines = _build_record_summary_lines()
        tomorrow_lines = _build_tomorrow_lookahead(df_all, tomorrow)

        if df.empty:
            report_lines = [
                f"# 🏒 NHL Totals Dashboard ({today})",
                f"*Updated: {now_ct} | Goalie Feed: {goalie_source_msg}*",
                "",
            ] + record_lines + [f"*No games scheduled for {today}.*", ""] + tomorrow_lines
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
                    if r["over_55_pct"] > 0.55 and net_delta >= 0.16:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED OVER TRAP: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG liked Over 5.5 ({round(r['over_55_pct']*100, 1)}%)*, but confirmed goalies provide **-{abs(net_delta):.2f} goal suppression**.\n"
                            f"  - Active Total drops from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Over 5.5 adjusts to {round(r['active_o55']*100, 1)}%)*."
                        )
                    elif r["under_65_pct"] > 0.55 and net_delta <= -0.16:
                        trap_alerts.append(
                            f"- 🛑 **CONFIRMED UNDER VULNERABILITY: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - *Base xG liked Under 6.5 ({round(r['under_65_pct']*100, 1)}%)*, but backups add **+{abs(net_delta):.2f} extra goals**.\n"
                            f"  - Active Total jumps from **{xg_fair}** $\\rightarrow$ **{g_fair}** *(Under 6.5 adjusts to {round(r['active_u65']*100, 1)}%)*."
                        )
                    elif r["over_55_pct"] > 0.55 and net_delta <= -0.12:
                        trap_alerts.append(
                            f"- 🔥 **CONFIRMED GREEN LIGHT OVER: {r['away']} @ {r['home']}** ({r['puck_drop_ct']}){r['b2b_tag']}\n"
                            f"  - High chance-creation boosted by backup netminders (**+{abs(net_delta):.2f} goals**).\n"
                            f"  - Active Total: **{g_fair}** | Over 5.5: **{round(r['active_o55']*100, 1)}%**"
                        )

            if trap_alerts:
                report.extend(trap_alerts)
            else:
                report.append("*No extreme goalie traps detected among confirmed starters.*")

            # --- 2. VERIFIED PURE DIRECTIONAL SIGNALS (NO MIDDLE TOSS-UPS) ---
            report.append("\n## 🔒 VERIFIED SIGNALS (Clear Directional Lean Only)")
            conf_df = df[df["both_confirmed"]].copy()

            c_o55 = conf_df[(conf_df["active_o55"] > 0.55) & (conf_df["active_u65"] <= 0.55)].sort_values("active_o55", ascending=False)
            c_u65 = conf_df[(conf_df["active_u65"] > 0.55) & (conf_df["active_o55"] <= 0.55)].sort_values("active_u65", ascending=False)
            c_toss = conf_df[(conf_df["active_o55"] > 0.55) & (conf_df["active_u65"] > 0.55)]

            if c_o55.empty and c_u65.empty:
                report.append("*No clear verified directional signals yet. Check back closer to puck drop.*")
            else:
                if not c_o55.empty:
                    report.append("### 📈 Verified Over 5.5")
                    for _, r in c_o55.iterrows():
                        prob = float(r["active_o55"])
                        badge = _tier_badge(prob)
                        sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                        report.append(f"- {badge} **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Over 5.5: **{round(prob*100, 1)}%**{sc}{r['b2b_tag']}")
                if not c_u65.empty:
                    report.append("### 📉 Verified Under 6.5")
                    for _, r in c_u65.iterrows():
                        prob = float(r["active_u65"])
                        badge = _tier_badge(prob)
                        sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                        report.append(f"- {badge} **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Total: **{r['active_fair']}** | Under 6.5: **{round(prob*100, 1)}%**{sc}{r['b2b_tag']}")

            # --- 3. MOBILE GOALIE MATCHUP & IMPACT TABLE ---
            report.append("\n## 🥅 GOALIE MATCHUP & IMPACT BREAKDOWN")
            report.append("| Time | Matchup | Away Goalie | Home Goalie | Impact | Total | Score | Status |")
            report.append("|:---|:---|:---|:---|:---:|:---:|:---:|:---:|")

            for _, r in df.iterrows():
                a_gsax = float(r.get("away_gsax", 0.0))
                h_gsax = float(r.get("home_gsax", 0.0))
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = r["fair_total"]
                g_fair = r["active_fair"]

                a_str = _format_goalie_cell(r["away_goalie"], a_gsax)
                h_str = _format_goalie_cell(r["home_goalie"], h_gsax)
                sc_compact = _compact_score(r.get("expected_score", ""))

                if not r["both_confirmed"]:
                    delta_str = "⏳ 0.00"
                elif net_delta >= 0.12:
                    delta_str = f"🧊 {-net_delta:+.2f}"
                elif net_delta <= -0.10:
                    delta_str = f"🔥 {-net_delta:+.2f}"
                elif net_delta != 0:
                    delta_str = f"{-net_delta:+.2f}"
                else:
                    delta_str = "➖ 0.00"

                status_icon = "🔒" if r["both_confirmed"] else "⏳"
                match_label = f"**{r['away']} @ {r['home']}**" + (" 🔋" if r["b2b_tag"] else "")

                report.append(f"| {r['puck_drop_ct']} | {match_label} | {a_str} | {h_str} | {delta_str} | {xg_fair} $\\rightarrow$ **{g_fair}** | {sc_compact} | {status_icon} |")

            # --- 4. PRELIMINARY PURE DIRECTIONAL SIGNALS ---
            unconf_df = df[~df["both_confirmed"]].copy()
            p_o55 = unconf_df[(unconf_df["over_55_pct"] > 0.55) & (unconf_df["under_65_pct"] <= 0.55)].sort_values("over_55_pct", ascending=False)
            p_u65 = unconf_df[(unconf_df["under_65_pct"] > 0.55) & (unconf_df["over_55_pct"] <= 0.55)].sort_values("under_65_pct", ascending=False)
            p_toss = unconf_df[(unconf_df["over_55_pct"] > 0.55) & (unconf_df["under_65_pct"] > 0.55)]

            if not p_o55.empty or not p_u65.empty:
                report.append("\n## ⏳ PRELIMINARY SIGNALS (Clear Lean, Pending Goalies)")
                for _, r in p_o55.iterrows():
                    prob = float(r["over_55_pct"])
                    badge = _tier_badge(prob)
                    sc = f" | Proj: {r['expected_score']}" if pd.notna(r.get("expected_score")) else ""
                    report.append(f"- {badge} *Over 5.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(prob*100, 1)}%**){sc} | {_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs {_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}")
                for _, r in p_u65.iterrows():
                    prob = float(r["under_65_pct"])
                    badge = _tier_badge(prob)
                    sc = f" | Proj: {r['expected_score']}" if pd.notna(r.get("expected_score")) else ""
                    report.append(f"- {badge} *Under 6.5:* **{r['away']} @ {r['home']}** ({r['puck_drop_ct']}) | Base: {r['fair_total']} (**{round(prob*100, 1)}%**){sc} | {_format_goalie_cell(r['away_goalie'], float(r.get('away_gsax', 0)))} vs {_format_goalie_cell(r['home_goalie'], float(r.get('home_gsax', 0)))}{r['b2b_tag']}")

            # --- 5. COLLAPSED MIDDLE TOSS-UPS (6.05–6.23) ---
            toss_lines = []
            for _, r in c_toss.iterrows():
                toss_lines.append(f"- 🔒 **{r['away']} @ {r['home']}** | Total: **{r['active_fair']}** | O5.5: {round(float(r['active_o55'])*100,1)}% vs U6.5: {round(float(r['active_u65'])*100,1)}%")
            for _, r in p_toss.iterrows():
                toss_lines.append(f"- ⏳ **{r['away']} @ {r['home']}** | Base: **{r['fair_total']}** | O5.5: {round(float(r['over_55_pct'])*100,1)}% vs U6.5: {round(float(r['under_65_pct'])*100,1)}%")

            if toss_lines:
                report += [
                    "",
                    "<details>",
                    f"<summary>⚖️ 6-Goal Middle Toss-Ups ({len(toss_lines)} Skipped Games — No Clear Side)</summary>",
                    "",
                    "*Projected right around 6.05–6.23 where both Over 5.5 and Under 6.5 hover near 55–58%:*",
                    "",
                ] + toss_lines + ["", "</details>"]

            # --- 6. TOMORROW'S LOOKAHEAD + LEGEND ---
            report.extend(tomorrow_lines)
            report += [
                "",
                "---",
                "*Legend: 🔥🔥 60.0%+ | ⚡ 57.5–59.9% | ✅ 55.0–57.4% | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🧊 Goalie Suppression | 🔥 Goalie Boost | 🔋 Back-to-Back*",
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
