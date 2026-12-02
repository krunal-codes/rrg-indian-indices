from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import mcp_rrg_server  # noqa: E402
import mcp_rrg_tools  # noqa: E402
import nifty500_screener  # noqa: E402


class ScreenerAndMcpTests(unittest.TestCase):
    def test_screen_sectors_and_industries_weekly(self) -> None:
        res = nifty500_screener.screen_sectors_and_industries(
            timeframe="weekly",
            benchmark="NIFTY_50",
            quadrants=["Leading", "Improving"],
            include_synthetic_industries=True,
        )
        self.assertEqual(res["timeframe"], "weekly")
        self.assertEqual(res["benchmark"], "NIFTY_50")
        self.assertGreater(res["officialIndicesCount"], 0)
        self.assertIn("byGroup", res)
        self.assertIn("byQuadrant", res)
        for row in res["officialIndices"]:
            self.assertIn(row["quadrant"], {"Leading", "Improving"})
            self.assertNotEqual(row["id"], "NIFTY_50")

    def test_screen_sectors_group_filter_and_grouping(self) -> None:
        sectoral_only = nifty500_screener.screen_sectors_and_industries(
            timeframe="weekly",
            benchmark="NIFTY_50",
            quadrants=["Leading", "Improving"],
            groups=["Sectoral"],
            include_synthetic_industries=False,
        )
        self.assertEqual(sectoral_only["groupsFilter"], ["Sectoral"])
        self.assertGreater(sectoral_only["officialIndicesCount"], 0)
        self.assertEqual(set(sectoral_only["byGroup"].keys()), {"Sectoral"})
        for row in sectoral_only["officialIndices"]:
            self.assertEqual(row["group"], "Sectoral")
            self.assertIn(row["quadrant"], {"Leading", "Improving"})

        with self.assertRaises(ValueError):
            nifty500_screener.screen_sectors_and_industries(groups=["InvalidGroup"])

    def test_screen_nifty500_stocks_industry_and_monthly(self) -> None:
        textiles = nifty500_screener.screen_nifty500_stocks(
            timeframe="weekly",
            benchmark="NIFTY_50",
            industry="Textiles",
            limit=50,
        )
        self.assertEqual(textiles["industryFilter"], ["Textiles"])
        self.assertGreater(textiles["matchedCount"], 0)
        for stock in textiles["stocks"]:
            self.assertEqual(stock["industry"], "Textiles")

        monthly_li = nifty500_screener.screen_nifty500_stocks(
            timeframe="monthly",
            benchmark="NIFTY_50",
            quadrants=["Leading", "Improving"],
            limit=25,
        )
        self.assertEqual(monthly_li["timeframe"], "monthly")
        self.assertGreater(monthly_li["matchedCount"], 0)
        self.assertLessEqual(len(monthly_li["stocks"]), 25)

    def test_industry_stocks_rrg_payload_weekly_and_monthly_only(self) -> None:
        payload = nifty500_screener.build_industry_stocks_rrg_payload("Textiles", benchmark="NIFTY_50")
        self.assertEqual(payload["industry"], "Textiles")
        self.assertEqual(payload["timeframes"], ["weekly", "monthly"])
        self.assertGreater(payload["stockCount"], 0)
        for inst in payload["instruments"]:
            self.assertIn("weekly", inst["series"])
            self.assertIn("monthly", inst["series"])
            self.assertNotIn("daily", inst["series"])

    def test_find_top_down_leaders_monthly(self) -> None:
        res = nifty500_screener.find_top_down_leaders(
            timeframe="monthly",
            benchmark="NIFTY_50",
            quadrants=["Leading", "Improving"],
        )
        self.assertEqual(res["timeframe"], "monthly")
        self.assertGreater(res["officialLeadersCount"], 0)
        self.assertGreater(res["syntheticIndustryLeadersCount"], 0)
        self.assertGreater(res["subIndustryLeadersCount"], 0)

    def test_sub_industries_screener_and_payload(self) -> None:
        subs = nifty500_screener.screen_sub_industries(
            timeframe="monthly",
            benchmark="NIFTY_50",
            quadrants=["Leading", "Improving"],
        )
        self.assertGreater(subs["subIndustriesCount"], 0)
        self.assertIn("parentIndustry", subs["subIndustries"][0])
        self.assertIn("byParentIndustry", subs)
        self.assertIn("byQuadrant", subs)

        fin_subs = nifty500_screener.screen_sub_industries(
            timeframe="weekly",
            benchmark="NIFTY_50",
            parent_industry="Financial Services",
        )
        self.assertGreater(fin_subs["subIndustriesCount"], 0)
        self.assertEqual(list(fin_subs["byParentIndustry"].keys()), ["Financial Services"])
        for row in fin_subs["subIndustries"]:
            self.assertEqual(row["parentIndustry"], "Financial Services")

        aero = nifty500_screener.build_sub_industry_stocks_rrg_payload(
            "Aerospace & Defense",
            benchmark="NIFTY_50",
        )
        self.assertEqual(aero["subIndustry"], "Aerospace & Defense")
        self.assertEqual(aero["timeframes"], ["weekly", "monthly"])
        self.assertEqual(aero["stockCount"], 8)
        for inst in aero["instruments"]:
            self.assertIn("weekly", inst["series"])
            self.assertIn("monthly", inst["series"])
            self.assertNotIn("daily", inst["series"])

    def test_mcp_tools_and_timeframe_guard(self) -> None:
        regime = mcp_rrg_server.get_market_risk_regime("monthly")
        self.assertEqual(regime["timeframe"], "monthly")
        self.assertIn("summary", regime)

        phase = mcp_rrg_server.get_nifty500_market_phase()
        self.assertIn("nifty500Phase", phase)

        sub_mcp = mcp_rrg_server.screen_sub_industries(timeframe="weekly", benchmark="NIFTY_50")
        self.assertGreater(sub_mcp["subIndustriesCount"], 50)

        aero_stocks = mcp_rrg_server.screen_nifty500_stocks(
            timeframe="weekly",
            sub_industry="Aerospace & Defense",
            limit=20,
        )
        self.assertEqual(aero_stocks["subIndustryFilter"], "Aerospace & Defense")
        self.assertEqual(aero_stocks["matchedCount"], 8)

        stress = mcp_rrg_server.get_market_stress_and_breadth()
        self.assertIn("breadth", stress)
        self.assertIn("globalStress", stress)

        flows = mcp_rrg_server.get_macro_and_fpi_flows(top_sectors=5)
        self.assertEqual(flows["nsdlSectorsCount"], 5)
        self.assertIn("fiiDiiLatest", flows)

        asset_cap = mcp_rrg_server.get_india_asset_and_cap_rrg(timeframe="weekly")
        asset_ids = {r["id"] for r in asset_cap["instruments"]}
        self.assertIn("GOLD_BEES", asset_ids)
        self.assertIn("NIFTY_MIDCAP_150", asset_ids)

        rot_m = mcp_rrg_server.get_sector_rotation_summary(timeframe="monthly")
        self.assertEqual(rot_m["timeframe"], "monthly")
        self.assertGreater(rot_m["count"], 30)

        world = mcp_rrg_server.screen_world_rrg(timeframe="monthly", benchmark="ACWI")
        self.assertGreater(world["count"], 40)

        trail = mcp_rrg_server.get_instrument_rrg_trail("NIFTY_IT", universe="india", timeframe="weekly", tail_length=5)
        self.assertEqual(trail["trailCount"], 5)

        guide = mcp_rrg_server.get_terminal_guide()
        self.assertIn("Weekly & Monthly", guide)

        with self.assertRaises(ValueError):
            mcp_rrg_server.screen_nifty500_stocks(timeframe="daily")

        with self.assertRaises(ValueError):
            mcp_rrg_server.screen_sectors_and_industries(timeframe="daily")

        with self.assertRaises(ValueError):
            mcp_rrg_server.screen_sub_industries(timeframe="daily")

        with self.assertRaises(ValueError):
            mcp_rrg_server.find_top_down_leaders(timeframe="daily")

    def test_full_app_mcp_tools(self) -> None:
        world = mcp_rrg_tools.screen_world_rrg(timeframe="weekly", benchmark="ACWI", quadrants=["Leading", "Improving"])
        self.assertEqual(world["timeframe"], "weekly")
        self.assertEqual(world["benchmark"], "ACWI")
        self.assertIn("byGroup", world)
        self.assertIn("byQuadrant", world)
        self.assertGreater(world["matchedCount"], 0)

        multi = mcp_rrg_tools.screen_india_multi_asset(timeframe="weekly", benchmark="NIFTY_50")
        self.assertGreater(multi["matchedCount"], 0)
        self.assertIn("byQuadrant", multi)

        trail = mcp_rrg_tools.get_rrg_trail("NIFTY_FMCG", universe="india", timeframe="weekly", tail_length=5)
        self.assertEqual(trail["instrumentId"], "NIFTY_FMCG")
        self.assertEqual(trail["tailLength"], 5)

        ti = mcp_rrg_tools.get_terminal_intelligence()
        self.assertIn("nifty500Phase", ti)
        self.assertIn("rotationIntelligence", ti)

        crises = mcp_rrg_tools.get_crisis_replay()
        self.assertGreater(crises["crisesCount"], 0)


if __name__ == "__main__":
    unittest.main()
