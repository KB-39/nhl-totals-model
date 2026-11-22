# signals.py
import pandas as pd
import numpy as np
import os
import config
from datetime import datetime, timezone, timedelta
from forward_log import (
    compute_signal_stats,
    compute_directional_stats,
    compute_tier_breakdown,
    compute_rolling_stats,
    compute_streak_and_last_n,
)

try:
    from zoneinfo import ZoneInfo
    CT_TZ = ZoneInfo("America/Chicago")
except Exception:
    CT_TZ = timezone(timedelta(hours=-6))


def _format_ct_time(utc_str):
    try:
        dt = pd.to_datetime(utc_str, utc=True)
        return dt.astimezone(CT_TZ).strftime("%I:%M%p").lstrip("0").lower() + " CT"
    except Exception:
        return "TBD"


def _compact_goalie(goalie_str, gsax):
    s = str(goalie_str)
    if "(" in s:
        name = s.split("(")[0].strip()
        status = s.split("(")[1].replace(")", "").strip().upper()
    else:
        name, status = s.strip(), "UNKNOWN"

    last_name = name.split()[-1] if name else "Unknown"
    dot = "🟢" if status == "CONFIRMED" else ("🟡" if status == "PROJECTED" else "⚪")
    return f"{dot} {last_name} ({gsax:+.2f})"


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


def _build_hud_table():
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
        dir_stats = compute_directional_stats(m, "over_55_pct", "under_65_pct")
        dw, dl, dp = dir_stats["combined"] if dir_stats else (0, 0, 0.0)

        r7 = compute_rolling_stats(m, days=7)
        rw, rl, rp = r7["combined"] if (r7 and r7.get("combined")) else (0, 0, 0.0)

        streak_info = compute_streak_and_last_n(m, n=10)
        streak_str = streak_info["streak"] if streak_info else "N/A"
        lnw, lnl, lnp, _ = streak_info["last_n"] if streak_info else (0, 0, 0.0, 0)

        return [
            f"## 🏆 Performance HUD ({stats['n_games']} Graded Games)",
            "| All-Time (>55%) | Directional | Last 7 Days | Last 10 | Streak |",
            "|:---:|:---:|:---:|:---:|:---:|",
            f"| **{cw}-{cl} ({cp}%)** | **{dw}-{dl} ({dp}%)** | **{rw}-{rl} ({rp}%)** | **{lnw}-{lnl} ({lnp}%)** | **{streak_str}** |",
            ""
        ]
    except Exception:
        return []


def _build_latest_slate_drawer():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if not os.path.exists(graded_path):
        return []
    try:
        m = pd.read_csv(graded_path)
        if m.empty:
            return []
        latest_date = str(m["game_date"].max())
        recap = m[m["game_date"].astype(str) == latest_date]
        if recap.empty:
            return []

        rw, rl = 0, 0
        recap_bullets = []
        y_col = "settlement_total_goals" if "settlement_total_goals" in recap.columns else "actual_total_goals"
        for _, r in recap.iterrows():
            act = float(r[y_col])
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
            sig_txt = " | ".join(sigs) if sigs else "No signal"
            recap_bullets.append(f"- **{r['away_team']} @ {r['home_team']}** | Fair: {fair_v:.2f} | Final: **{int(act)}** | {sig_txt}")

        rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
        return [
            "<details>",
            f"<summary>📅 Latest Slate ({latest_date}): <strong>{rw}-{rl} ({rpct}%)</strong> — Tap to expand</summary>",
            "",
        ] + recap_bullets + ["", "</details>", ""]
    except Exception:
        return []


def _build_tier_table_drawer():
    graded_path = os.path.join(config.DATA_DIR, "graded_predictions.csv")
    if not os.path.exists(graded_path):
        return []
    try:
        m = pd.read_csv(graded_path)
        if m.empty:
            return []
        tiers = compute_tier_breakdown(m, "over_55_pct", "under_65_pct")
        if not tiers:
            return []

        lines = [
            "<details>",
            "<summary>📊 Signal Strength Tier Breakdown — Tap to expand</summary>",
            "",
            "| Signal Tier (Pure xG) | Record | Win % | Expected % |",
            "|:---|:---:|:---:|:---:|",
        ]
        for t in tiers:
            lines.append(f"| {t['label']} | {t['w']}-{t['l']} | **{t['win_pct']}%** | {t['exp_pct']}% |")
        lines += ["", "</details>", ""]
        return lines
    except Exception:
        return []


def _build_tomorrow_lookahead(df_all, tomorrow_str):
    df_tom = df_all[df_all["date"] == tomorrow_str].copy()
    if df_tom.empty:
        return []

    lines = [
        "<details>",
        f"<summary>🔮 Tomorrow's Early Lookahead ({tomorrow_str} — {len(df_tom)} Games) — Tap to expand</summary>",
        "",
        "| Time | Matchup | Base xG | Early Lean |",
        "|:---|:---|:---:|:---|",
    ]

    for _, r in df_tom.iterrows():
        o55 = float(r["over_55_pct"])
        u65 = float(r["under_65_pct"])
        fair = float(r["fair_total"])
        tm = _format_ct_time(r.get("start_time_utc", ""))

        if o55 >= 0.60:
            lean = f"🔥🔥 **Over 5.5 ({round(o55*100,1)}%)**"
        elif o55 > 0.55:
            lean = f"⚡ Over 5.5 ({round(o55*100,1)}%)"
        elif u65 >= 0.60:
            lean = f"🔥🔥 **Under 6.5 ({round(u65*100,1)}%)**"
        elif u65 > 0.55:
            lean = f"⚡ Under 6.5 ({round(u65*100,1)}%)"
        else:
            lean = "➖ Toss-Up"

        lines.append(f"| {tm} | **{r['away']} @ {r['home']}** | {fair:.2f} | {lean} |")

    lines += ["", "</details>", ""]
    return lines


def _build_architecture_drawer():
    return [
        "<details>",
        "<summary>🧠 Quantitative Model Architecture & Specs — Tap to expand</summary>",
        "",
        "- **Core Engine:** 8-dimension Joint Ridge Regression trained on modern-era seasons (2021+).",
        "- **Settlement Target:** Sportsbook-Settled Totals (`actual_total_goals` + 1.0 for shootout deciders).",
        "- **Features:** 5v5 Score-Venue Flurry-Adjusted xGF/xGA & Special Teams xGF/xGA (`All - 5v5`).",
        "- **Temporal Weighting:** Exponential Moving Average (`halflife=15`) blended 50/50 with season expanding mean.",
        "- **Probability Engine:** Empirical goal distribution (PMF) exponentially tilted via Brent's method to match expected mean.",
        "- **Goalie Layer:** Bayesian-stabilized 2025+2026 GSAx/60 net-specific suppression scaled by `0.40x` transfer weight.",
        "- **Data Integrity:** Strict pre-puck-drop freezing (`now < start_time_utc`) preventing all look-ahead bias.",
        "",
        "</details>",
        ""
    ]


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

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime("%Y-%m-%d")
        tomorrow = (us_now + timedelta(days=1)).strftime("%Y-%m-%d")
        now_ct = datetime.now(timezone.utc).astimezone(CT_TZ).strftime("%b %d, %I:%M %p").lstrip("0") + " CT"

        b2b_teams = _get_b2b_teams(today)
        df = df_all[df_all["date"] == today].copy()

        # Header
        report = [
            f"# 🏒 NHL Totals Command Center",
            f"*{now_ct} | Feeds: 🟢 Live MoneyPuck & ESPN Synced*",
            "",
        ]

        # Action Buttons
        repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
        if repo:
            p_url = f"https://github.com/{repo}/actions/workflows/phase7_project.yml"
            e_url = f"https://github.com/{repo}/actions/workflows/phase2_pipeline.yml"
            report.append(
                f"[![Run Projections](https://img.shields.io/badge/Run_Projections-238636?style=for-the-badge&logo=githubactions&logoColor=white)]({p_url}) "
                f"[![Score Yesterday](https://img.shields.io/badge/Score_Yesterday-1f6feb?style=for-the-badge&logo=githubactions&logoColor=white)]({e_url})\n"
            )

        # Performance HUD
        report.extend(_build_hud_table())
        report.append("---\n")

        if df.empty:
            report += [
                "## 🎯 TODAY'S BOARD: OFF DAY (0 Games Scheduled)",
                f"> *No NHL games scheduled for today ({today}).*",
                f"> **Next Slate:** Tomorrow features **{len(df_all[df_all['date'] == tomorrow])} games**! Check the early lookahead below.\n",
            ]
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
            df["book_num"] = pd.to_numeric(df.get("book_line"), errors="coerce")

            # Determine each game's primary Model Call
            def get_model_call(r):
                fair = float(r["active_fair"])
                bk = r["book_num"]
                o55 = float(r["active_o55"])
                u65 = float(r["active_u65"])
                confirmed = r["both_confirmed"]

                if confirmed:
                    if pd.notna(bk):
                        if bk == 5.5 and o55 >= 0.55:
                            return f"🔥 **Over 5.5 ({round(o55*100)}%)**"
                        elif bk == 6.5 and u65 >= 0.55:
                            return f"🧊 **Under 6.5 ({round(u65*100)}%)**"
                        elif bk == 6.5 and o55 >= 0.60:
                            return f"🎯 **Alt O5.5 ({round(o55*100)}%)**"
                        elif bk == 5.5 and u65 >= 0.60:
                            return f"🎯 **Alt U6.5 ({round(u65*100)}%)**"
                        else:
                            return "➖ Pass (Priced In)"
                    else:
                        if o55 >= 0.58: return f"🔥 Over 5.5 ({round(o55*100)}%)"
                        elif u65 >= 0.58: return f"🧊 Under 6.5 ({round(u65*100)}%)"
                        else: return "➖ Pass (Toss-Up)"
                else:
                    if pd.notna(bk):
                        diff = fair - float(bk)
                        if diff >= 0.50: return f"⏳ Lean O{bk:.1f} ({diff:+.2f})"
                        elif diff <= -0.40: return f"⏳ Lean U{bk:.1f} ({diff:+.2f})"
                        else: return "⏳ Pass (No Edge)"
                    else:
                        if o55 >= 0.58: return f"⏳ Lean O5.5 ({round(o55*100)}%)"
                        elif u65 >= 0.58: return f"⏳ Lean U6.5 ({round(u65*100)}%)"
                        else: return "⏳ Pass (Toss-Up)"

            df["call_str"] = df.apply(get_model_call, axis=1)

            # TOP ACTIONABLE PICKS (Max 2-3 verified plays)
            actionable = []
            for _, r in df[df["both_confirmed"]].iterrows():
                call = r["call_str"]
                if "🔥" in call or "🎯" in call or "🧊" in call:
                    sc = f" *(Proj: {r['expected_score']})*" if pd.notna(r.get("expected_score")) else ""
                    actionable.append(
                        f"> {call} — **{r['away']} @ {r['home']}** ({_format_ct_time(r.get('start_time_utc',''))}) | "
                        f"Model: **{float(r['active_fair']):.2f}** vs Book: **{r['book_num']}**{sc}"
                    )

            # Goalie Traps to watch
            traps = []
            for _, r in df[df["both_confirmed"]].iterrows():
                net_delta = float(r.get("net_goalie_delta", 0.0))
                xg_fair = float(r["fair_total"])
                g_fair = float(r["active_fair"])
                bk = r["book_num"]
                if r["over_55_pct"] > 0.55 and net_delta >= 0.16:
                    traps.append(f"> 🛑 **TRAP FADE:** Avoid Over on **{r['away']} @ {r['home']}** — Goalies suppress -{abs(net_delta):.2f} ({xg_fair:.2f} $\\rightarrow$ **{g_fair:.2f}**)")

            report.append("## 🎯 Today's Action Card")
            if actionable:
                report.extend(actionable)
            else:
                report.append("> *No verified edges active right now. Check table below as goalies confirm.*")
            if traps:
                report.extend(traps)
            report.append("\n---\n")

            # MASTER SLATE TABLE (ONE UNIFIED TABLE)
            report.append("## 📋 Today's Master Slate Table")
            report.append("| Time | Matchup | Goalies (Away / Home) | Model | Book | Model Call |")
            report.append("|:---|:---|:---|:---:|:---:|:---|")

            for _, r in df.sort_values("start_time_utc").iterrows():
                tm = _format_ct_time(r.get("start_time_utc", ""))
                a_gsax = float(r.get("away_gsax", 0.0))
                h_gsax = float(r.get("home_gsax", 0.0))
                g_str = f"{_compact_goalie(r['away_goalie'], a_gsax)} / {_compact_goalie(r['home_goalie'], h_gsax)}"

                b2b = " 🔋" if (str(r["away"]) in b2b_teams or str(r["home"]) in b2b_teams) else ""
                match_str = f"**{r['away']} @ {r['home']}**{b2b}"

                fair_str = f"**{float(r['active_fair']):.2f}**"
                bk_val = r["book_num"]
                bk_str = f"{bk_val:.1f}" if pd.notna(bk_val) else "-"

                report.append(f"| {tm} | {match_str} | {g_str} | {fair_str} | {bk_str} | {r['call_str']} |")

            report.append("\n---\n")

        # COLLAPSIBLE DRAWERS
        report.append("## 📂 Archive & Deep Dives (Tap to Expand)")
        report.extend(_build_latest_slate_drawer())
        report.extend(_build_tier_table_drawer())
        report.extend(_build_tomorrow_lookahead(df_all, tomorrow))
        report.extend(_build_architecture_drawer())

        report.append("---\n*Legend: 🔥 Over | 🧊 Under | 🎯 Alt Line | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🔋 Back-to-Back*\n")

        full_output = "\n".join(report)

        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        out_path = os.path.join(config.REPORTS_DIR, "daily_signals.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(full_output)

        with open("README.md", "w", encoding="utf-8") as f:
            f.write(full_output)

        return {"status": "GREEN", "error": ""}

    except Exception as e:
        return {"status": "RED", "error": str(e)}


if __name__ == "__main__":
    print(generate_signals_report())
