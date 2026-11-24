# signals.py
import pandas as pd
import numpy as np
import os
import config
from datetime import datetime, timezone, timedelta
from forward_log import compute_official_action_stats, _resolve_row_pick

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


def _tier_badge(prob):
    if prob >= 0.60:
        return "🔥🔥"
    elif prob >= 0.575:
        return "⚡"
    return "✅"


def _compact_goalie(goalie_str):
    s = str(goalie_str)
    if "(" in s:
        name = s.split("(")[0].strip()
        status = s.split("(")[1].replace(")", "").strip().upper()
    else:
        name, status = s.strip(), "UNKNOWN"
    last_name = name.split()[-1] if name else "Unknown"
    dot = "🟢" if status == "CONFIRMED" else ("🟡" if status == "PROJECTED" else "⚪")
    return f"{dot} {last_name}"


def _format_table_call(r):
    pick = str(r.get("official_pick", "PASS")).upper()
    prob = float(r.get("pick_prob", 0) or 0)
    disp = str(r.get("call_display", "Pass"))

    if pick == "OVER 5.5":
        return f"{_tier_badge(prob)} 🔥 **OVER 5.5 ({round(prob*100)}%)**"
    elif pick == "UNDER 6.5":
        return f"{_tier_badge(prob)} 🧊 **UNDER 6.5 ({round(prob*100)}%)**"
    elif pick == "ALT OVER 5.5":
        return f"{_tier_badge(prob)} 🎯 **ALT O5.5 ({round(prob*100)}%)**"
    elif "Pending" in disp:
        return f"*{disp}*"
    else:
        clean_disp = disp.replace("➖ ", "")
        return f"*{clean_disp}*"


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

        stats = compute_official_action_stats(m)
        if not stats or stats["total"] == 0:
            return []

        return [
            f"## 🏆 Official Actionable Record ({stats['total']} Plays)",
            "| Official Plays Record | Win % | 🔥🔥 Tier 1 Record | Tier 1 Win % |",
            "|:---:|:---:|:---:|:---:|",
            f"| **{stats['w']}-{stats['l']}** | **{stats['pct']}%** | **{stats['t1_w']}-{stats['t1_l']}** | **{stats['t1_pct']}%** |",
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
        recap = m[m["game_date"].astype(str) == latest_date].copy()
        if recap.empty:
            return []

        y_col = "settlement_total_goals" if "settlement_total_goals" in recap.columns else "actual_total_goals"
        recap["resolved_pick"] = recap.apply(_resolve_row_pick, axis=1)
        action_recap = recap[recap["resolved_pick"] != "PASS"].copy()

        if action_recap.empty:
            return [
                "<details>",
                f"<summary>📅 Latest Slate ({latest_date}): <em>0 Official Plays (Disciplined Passes Only)</em></summary>",
                "", "*All games on this slate were disciplined market passes.*", "", "</details>", ""
            ]

        rw, rl = 0, 0
        recap_bullets = []
        for _, r in action_recap.iterrows():
            act = float(r[y_col])
            pick = str(r["resolved_pick"]).upper()
            fair_v = float(r["fair_total"])
            g_fair = float(r.get("fair_total_goalie", fair_v))

            hit = False
            if "OVER 5.5" in pick:
                hit = (act > 5.5)
            elif "UNDER 6.5" in pick:
                hit = (act < 6.5)

            if hit:
                rw += 1
            else:
                rl += 1

            sig_disp = r.get("call_display", pick)
            if not sig_disp or sig_disp == "PASS":
                sig_disp = pick
            bk_val = r.get("book_line", "-")
            recap_bullets.append(
                f"- **{r['away_team']} @ {r['home_team']}** | Model: {g_fair:.2f} (Book: {bk_val}) | Final: **{int(act)}** | {sig_disp} {'✅' if hit else '❌'}"
            )

        rpct = round(rw / (rw + rl) * 100, 1) if (rw + rl) > 0 else 0.0
        return [
            "<details>",
            f"<summary>📅 Latest Slate ({latest_date}): <strong>{rw}-{rl} ({rpct}%)</strong> — Tap to expand</summary>",
            "",
        ] + recap_bullets + ["", "</details>", ""]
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

        if o55 >= 0.595:
            lean = f"🔥🔥 **Over 5.5 ({round(o55*100)}%)**"
        elif o55 >= 0.555:
            lean = f"⚡ Over 5.5 ({round(o55*100)}%)"
        elif u65 >= 0.595:
            lean = f"🔥🔥 **Under 6.5 ({round(u65*100)}%)**"
        elif u65 >= 0.555:
            lean = f"⚡ Under 6.5 ({round(u65*100)}%)"
        else:
            lean = "➖ Pass (Toss-Up)"

        lines.append(f"| {tm} | **{r['away']} @ {r['home']}** | {fair:.2f} | {lean} |")

    lines += ["", "</details>", ""]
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
            df_all = df_all.merge(sched[["game_id", "start_time_utc"]].drop_duplicates("game_id"), on="game_id", how="left")

        us_now = datetime.now(timezone.utc) - timedelta(hours=12)
        today = us_now.strftime("%Y-%m-%d")
        tomorrow = (us_now + timedelta(days=1)).strftime("%Y-%m-%d")
        now_ct = datetime.now(timezone.utc).astimezone(CT_TZ).strftime("%b %d, %I:%M %p").lstrip("0") + " CT"

        b2b_teams = _get_b2b_teams(today)
        df = df_all[df_all["date"] == today].copy()

        report = [
            f"# 🏒 NHL Totals Command Center",
            f"*{now_ct} | Feeds: 🟢 Live MoneyPuck & ESPN Synced*",
            "",
        ]

        repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
        if repo:
            p_url = f"https://github.com/{repo}/actions/workflows/phase7_project.yml"
            e_url = f"https://github.com/{repo}/actions/workflows/phase2_pipeline.yml"
            report.append(
                f"[![Run Projections](https://img.shields.io/badge/Run_Projections-238636?style=for-the-badge&logo=githubactions&logoColor=white)]({p_url}) "
                f"[![Score Yesterday](https://img.shields.io/badge/Score_Yesterday-1f6feb?style=for-the-badge&logo=githubactions&logoColor=white)]({e_url})\n"
            )

        report.extend(_build_hud_table())
        report.append("---\n")

        if df.empty:
            report += [
                "## 🎯 TODAY'S BOARD: OFF DAY (0 Games Scheduled)",
                f"*No NHL games scheduled for today ({today}).*\n",
            ]
        else:
            # TODAY'S OFFICIAL PLAYS (HIGH-CONTRAST HEADINGS, NO DIM BLOCKQUOTES)
            official_plays = df[df["official_pick"].isin(["OVER 5.5", "UNDER 6.5", "ALT OVER 5.5"])].copy()

            report.append("## 🎯 Today's Official Plays")
            if not official_plays.empty:
                for _, best in official_plays.iterrows():
                    pick = str(best.get("official_pick", "")).upper()
                    prob = float(best.get("pick_prob", 0) or 0)
                    badge = _tier_badge(prob)
                    tm = _format_ct_time(best.get("start_time_utc", ""))
                    fair = float(best["fair_total_goalie"])
                    bk = best["book_line"]
                    g_a = _compact_goalie(best["away_goalie"])
                    g_h = _compact_goalie(best["home_goalie"])
                    sc = f" | Proj: `{best['expected_score']}`" if pd.notna(best.get("expected_score")) else ""
                    b2b = " 🔋" if (str(best["away"]) in b2b_teams or str(best["home"]) in b2b_teams) else ""

                    if pick == "ALT OVER 5.5":
                        label = f"🎯 **ALT OVER 5.5 (`{round(prob*100)}%`)**"
                    elif pick == "OVER 5.5":
                        label = f"🔥 **OVER 5.5 (`{round(prob*100)}%`)**"
                    else:
                        label = f"🧊 **UNDER 6.5 (`{round(prob*100)}%`)**"

                    report.append(
                        f"### {badge} {best['away']} @ {best['home']}{b2b} — {label}\n"
                        f"**{tm}** | Model: **`{fair:.2f}`** vs Book: **`{bk}`**{sc} | {g_a} / {g_h}\n"
                    )
            else:
                report.append("*No official plays active right now. Check the table below as starting goalies confirm.*\n")
            report.append("---\n")

            # MASTER SLATE TABLE
            report.append("## 📋 Today's Master Slate Table")
            report.append("| Time | Matchup | Goalies (Away / Home) | Model | Book | Model Call |")
            report.append("|:---|:---|:---|:---:|:---:|:---|")

            for _, r in df.sort_values("start_time_utc").iterrows():
                tm = _format_ct_time(r.get("start_time_utc", ""))
                g_str = f"{_compact_goalie(r['away_goalie'])} / {_compact_goalie(r['home_goalie'])}"

                b2b = " 🔋" if (str(r["away"]) in b2b_teams or str(r["home"]) in b2b_teams) else ""
                match_str = f"**{r['away']} @ {r['home']}**{b2b}"

                fair_str = f"**{float(r['fair_total_goalie']):.2f}**"
                bk_val = r["book_line"]
                bk_str = f"{float(bk_val):.1f}" if pd.notna(bk_val) and bk_val != "" else "-"

                call_str = _format_table_call(r)
                report.append(f"| {tm} | {match_str} | {g_str} | {fair_str} | {bk_str} | {call_str} |")

            report.append("\n---\n")

        # DRAWERS
        report.append("## 📂 Archive & Deep Dives (Tap to Expand)")
        report.extend(_build_latest_slate_drawer())
        report.extend(_build_tomorrow_lookahead(df_all, tomorrow))

        report.append("---\n*Legend: 🔥🔥 60%+ | ⚡ 57.5%+ | ✅ 55.5%+ | 🔥 Over | 🧊 Under | 🎯 Alt Line | 🟢 Confirmed | 🟡 Projected | ⚪ Unknown | 🔋 Back-to-Back*\n")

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
