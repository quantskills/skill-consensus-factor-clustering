#!/usr/bin/env python3
from curve_runtime import run_curve
from hierarchical_methods import CurveMethods, configure_gamma, consensus

if __name__ == '__main__':
    run_curve('consensus', consensus, configure_gamma)
