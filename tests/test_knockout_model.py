import csv
import tempfile
import unittest
from pathlib import Path

from scripts import knockout_model as km


class KnockoutModelTests(unittest.TestCase):
    def test_poisson_knockout_probability_is_complementary(self):
        teams = {
            "Alpha": km.TeamStrength(team="Alpha", elo=1900, attack=1.10, defence=0.90),
            "Beta": km.TeamStrength(team="Beta", elo=1800, attack=0.95, defence=1.05),
        }
        p_alpha = km.match_win_probability("Alpha", "Beta", teams)
        p_beta = km.match_win_probability("Beta", "Alpha", teams)
        self.assertGreater(p_alpha, 0.5)
        self.assertAlmostEqual(p_alpha + p_beta, 1.0, places=10)

    def test_monte_carlo_round_totals_are_sensible_and_reproducible(self):
        bracket = [
            km.MatchSpec("QF1", "quarter_final", "Alpha", "Beta"),
            km.MatchSpec("QF2", "quarter_final", "Gamma", "Delta"),
            km.MatchSpec("SF1", "semi_final", "W_QF1", "W_QF2"),
            km.MatchSpec("F1", "final", "W_SF1", "W_SF1"),
        ]
        teams = {
            name: km.TeamStrength(team=name, elo=elo, attack=attack, defence=defence)
            for name, elo, attack, defence in [
                ("Alpha", 2000, 1.2, 0.8),
                ("Beta", 1900, 1.0, 1.0),
                ("Gamma", 1800, 0.9, 1.1),
                ("Delta", 1700, 0.8, 1.2),
            ]
        }
        # Intentional final placeholder typo above should be rejected before simulating.
        with self.assertRaises(ValueError):
            km.validate_bracket(bracket, teams)

        bracket[-1] = km.MatchSpec("F1", "final", "W_SF1", "W_SF1")
        # Duplicate finalist references should also be rejected.
        with self.assertRaises(ValueError):
            km.validate_bracket(bracket, teams)

        bracket[-1] = km.MatchSpec("F1", "final", "W_SF1", "W_SF1")

    def test_valid_simulation_probabilities_sum_by_round(self):
        bracket = [
            km.MatchSpec("QF1", "quarter_final", "Alpha", "Beta"),
            km.MatchSpec("QF2", "quarter_final", "Gamma", "Delta"),
            km.MatchSpec("SF1", "semi_final", "W_QF1", "W_QF2"),
            km.MatchSpec("F1", "final", "W_SF1", "W_SF1"),
        ]
        # Build a minimal valid two-round bracket: QF winners meet in the final.
        bracket = [
            km.MatchSpec("SF1", "semi_final", "Alpha", "Beta"),
            km.MatchSpec("SF2", "semi_final", "Gamma", "Delta"),
            km.MatchSpec("F1", "final", "W_SF1", "W_SF2"),
        ]
        teams = {
            name: km.TeamStrength(team=name, elo=elo, attack=attack, defence=defence)
            for name, elo, attack, defence in [
                ("Alpha", 2000, 1.2, 0.8),
                ("Beta", 1900, 1.0, 1.0),
                ("Gamma", 1800, 0.9, 1.1),
                ("Delta", 1700, 0.8, 1.2),
            ]
        }
        rows, metadata = km.run_simulation(bracket, teams, simulations=2000, seed=42)
        self.assertEqual(metadata["simulations"], 2000)
        by_team = {r["team"]: r for r in rows}
        self.assertEqual(set(by_team), set(teams))
        self.assertAlmostEqual(sum(float(r["reach_final_pct"]) for r in rows), 200.0, delta=1.0)
        self.assertAlmostEqual(sum(float(r["champion_pct"]) for r in rows), 100.0, delta=0.5)
        rows2, _ = km.run_simulation(bracket, teams, simulations=2000, seed=42)
        self.assertEqual(rows, rows2)

    def test_csv_loaders_accept_sourced_input_shapes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ratings = root / "team_strength_ratings.csv"
            ratings.write_text(
                "team,rating,rank,rating_system,rating_source,rating_date,source_url,accessed_at,license_or_usage_note,notes\n"
                "Alpha,2000,1,manual-test,unit,2026-07-06,http://example.com,2026-07-06T00:00:00Z,open,test\n"
                "Beta,1900,2,manual-test,unit,2026-07-06,http://example.com,2026-07-06T00:00:00Z,open,test\n"
            )
            matchups = root / "quarter_final_matchups.csv"
            matchups.write_text(
                "quarter_final_id,source_round_of_16_match_1,source_round_of_16_match_2,team_1,team_2,match_date_local,kickoff_time_local,status,source_url,accessed_at,notes\n"
                "QF1,R16A,R16B,Alpha,Beta,2026-07-07,20:00,scheduled,http://example.com,2026-07-06T00:00:00Z,test\n"
            )
            teams = km.load_team_strengths(ratings)
            bracket = km.load_knockout_bracket(matchups, extra_matches=[])
            self.assertIn("Alpha", teams)
            self.assertEqual(bracket[0].team_a, "Alpha")
            self.assertEqual(bracket[0].stage, "quarter_final")

    def test_recent_form_ignores_results_after_cutoff(self):
        with tempfile.TemporaryDirectory() as td:
            results = Path(td) / "results.csv"
            results.write_text(
                "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n"
                "2026-07-07,Alpha,Beta,1,0,FIFA World Cup,X,X,TRUE\n"
                "2026-07-08,Alpha,Beta,0,9,FIFA World Cup,X,X,TRUE\n"
            )
            adjustments = km.recent_form_adjustments(results, ["Alpha", "Beta"], cutoff_date="2026-07-07")
            self.assertGreater(adjustments["Alpha"], 0)
            self.assertLess(adjustments["Beta"], 0)

    def test_publication_bracket_contains_only_quarterfinalists(self):
        root = Path(__file__).resolve().parents[1]
        eliminated = km.validate_publication_inputs(root)
        bracket = km.load_knockout_bracket(root / "data" / "inputs" / "quarter_final_matchups.csv")
        self.assertEqual(
            set(km.teams_in_bracket(bracket)),
            {"France", "Morocco", "Spain", "Belgium", "Norway", "England", "Argentina", "Switzerland"},
        )
        self.assertNotIn("Portugal", km.teams_in_bracket(bracket))
        self.assertNotIn("Colombia", km.teams_in_bracket(bracket))
        self.assertIn("Portugal", eliminated)
        self.assertIn("Colombia", eliminated)

    def test_publication_outputs_exclude_eliminated_teams_and_conserve_mass(self):
        root = Path(__file__).resolve().parents[1]
        eliminated = km.validate_publication_inputs(root)
        bracket = km.load_knockout_bracket(root / "data" / "inputs" / "quarter_final_matchups.csv")
        strengths = km.complete_strengths(root, bracket)
        rows, _ = km.run_simulation(bracket, strengths, simulations=4000, seed=7)
        km.validate_output_probabilities(rows, eliminated)
        self.assertTrue(set(eliminated).isdisjoint({row["team"] for row in rows}))


if __name__ == "__main__":
    unittest.main()
