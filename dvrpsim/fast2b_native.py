"""FAST2-B native R-tree evaluator with immutable per-tree program caching."""

NATIVE_R_EVALUATIONS = 0

def install(tree_program):
    import dpdp_gp

    ranker_type = dpdp_gp.TreeRanker
    original_call = ranker_type.__call__
    if getattr(original_call, "_fast2b_native", False):
        return

    def native_call(self, features, vehicle_num=None):
        global NATIVE_R_EVALUATIONS
        if getattr(self, "role", None) != "R":
            return original_call(self, features, vehicle_num)
        NATIVE_R_EVALUATIONS += 1
        self.stats["evaluations"] += 1
        try:
            program = getattr(self, "_fast2b_program", None)
            if program is None:
                program = tree_program(self.tree, self.schema)
                self._fast2b_program = program
            score, divisions, saturations = program.evaluate(features)
            self.stats["protected_divisions"] += divisions
            self.stats["saturations"] += saturations
            return score
        except (ArithmeticError, ValueError, TypeError) as error:
            self.stats["numeric_errors"] += 1
            raise dpdp_gp.NumericTreeError(str(error)) from error

    native_call._fast2b_native = True
    ranker_type.__call__ = native_call
