#!/usr/bin/env python
"""
Test runner for the finance ledger system.

This script discovers and runs all tests in the test suite.
"""
import unittest
import sys
import os
from pathlib import Path
import argparse
import time


def setup_test_environment():
    """Set up the test environment."""
    # Add src to Python path
    project_root = Path(__file__).parent
    src_path = project_root / "src"
    
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))
    
    # Add tests to Python path
    tests_path = project_root / "tests"
    if str(tests_path) not in sys.path:
        sys.path.insert(0, str(tests_path))


def discover_tests(test_dir: str = None, pattern: str = "test_*.py"):
    """Discover test cases."""
    if test_dir is None:
        test_dir = Path(__file__).parent / "tests"
    else:
        test_dir = Path(test_dir)
    
    loader = unittest.TestLoader()
    suite = loader.discover(str(test_dir), pattern=pattern, top_level_dir=str(test_dir))
    
    return suite


def run_tests(test_suite, verbosity: int = 2, failfast: bool = False):
    """Run the test suite."""
    runner = unittest.TextTestRunner(
        verbosity=verbosity,
        failfast=failfast,
        stream=sys.stdout,
        buffer=True  # Capture print statements
    )
    
    start_time = time.time()
    result = runner.run(test_suite)
    end_time = time.time()
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped) if hasattr(result, 'skipped') else 0}")
    print(f"Time taken: {end_time - start_time:.2f} seconds")
    
    if result.failures:
        print(f"\nFAILURES ({len(result.failures)}):")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print(f"\nERRORS ({len(result.errors)}):")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    success_rate = (result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100 if result.testsRun > 0 else 0
    print(f"\nSUCCESS RATE: {success_rate:.1f}%")
    
    if result.wasSuccessful():
        print("[PASS] ALL TESTS PASSED!")
        return 0
    else:
        print("[FAIL] SOME TESTS FAILED!")
        return 1


def run_specific_test_file(test_file: str, verbosity: int = 2):
    """Run tests from a specific file."""
    loader = unittest.TestLoader()
    
    # Convert file path to module name
    test_path = Path(test_file)
    if not test_path.exists():
        print(f"Error: Test file {test_file} does not exist")
        return 1
    
    # Load the specific test file
    try:
        spec = unittest.util.spec_from_file_location("test_module", test_path)
        test_module = unittest.util.module_from_spec(spec)
        spec.loader.exec_module(test_module)
        
        suite = loader.loadTestsFromModule(test_module)
        return run_tests(suite, verbosity)
        
    except Exception as e:
        print(f"Error loading test file: {e}")
        return 1


def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(description="Run finance ledger tests")
    parser.add_argument(
        "--test-dir", 
        help="Directory to search for tests (default: ./tests)",
        default=None
    )
    parser.add_argument(
        "--pattern",
        help="Test file pattern (default: test_*.py)",
        default="test_*.py"
    )
    parser.add_argument(
        "--file",
        help="Run tests from specific file only",
        default=None
    )
    parser.add_argument(
        "--unit",
        action="store_true",
        help="Run unit tests only"
    )
    parser.add_argument(
        "--integration", 
        action="store_true",
        help="Run integration tests only"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="count",
        default=1,
        help="Increase verbosity (use -v, -vv, or -vvv)"
    )
    parser.add_argument(
        "--failfast",
        action="store_true", 
        help="Stop on first failure"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available tests without running them"
    )
    
    args = parser.parse_args()
    
    # Setup environment
    setup_test_environment()
    
    print("Finance Ledger Test Suite")
    print("=" * 50)
    
    # Handle specific file
    if args.file:
        return run_specific_test_file(args.file, args.verbose)
    
    # Determine test directory
    if args.unit:
        test_dir = Path(__file__).parent / "tests" / "unit"
    elif args.integration:
        test_dir = Path(__file__).parent / "tests" / "integration"
    else:
        test_dir = args.test_dir
    
    # Discover tests
    try:
        test_suite = discover_tests(test_dir, args.pattern)
    except Exception as e:
        print(f"Error discovering tests: {e}")
        return 1
    
    # List tests if requested
    if args.list:
        print("\nDiscovered Tests:")
        print("-" * 30)
        for test_group in test_suite:
            for test_case in test_group:
                for test in test_case:
                    print(f"  {test.id()}")
        return 0
    
    # Run tests
    return run_tests(test_suite, args.verbose, args.failfast)


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)