"""
Tests for __init__.py collection behavior.

This module tests the fix for the regression in pytest 5.2.3 where
pytest would try to collect any __init__.py file under the current
directory, even if it wasn't part of a test package.
"""
import pytest


class TestInitCollection:
    def test_init_not_collected_without_test_files(self, testdir):
        """
        Test that __init__.py is NOT collected if the directory has no test files.

        This is a regression test for issue where pytest 5.2.3 would try to
        import any __init__.py file under the current directory, causing
        errors for packages that can't be imported (e.g., Windows-only packages
        on Linux).
        """
        # Create a package directory with __init__.py but no test files
        testdir.makepyfile(
            **{
                "foobar/__init__.py": "assert False, 'This should not be imported'",
                "test_foo": "def test_pass(): pass",
            }
        )

        # Run pytest collection
        result = testdir.runpytest("--collect-only")

        # Should succeed without trying to import foobar/__init__.py
        result.stdout.fnmatch_lines(["*test_foo.py*"])
        assert "foobar/__init__.py" not in result.stdout.str()
        result.assert_outcomes()

    def test_init_collected_with_test_files(self, testdir):
        """
        Test that __init__.py IS collected if the directory has test files.

        This ensures that tests defined in __init__.py (e.g., with
        @pytest.mark.skip) are properly collected and executed.
        """
        # Create a package with __init__.py containing a test and other test files
        testdir.makepyfile(
            **{
                "testpkg/__init__.py": """
import pytest

@pytest.mark.skip(reason="test in init")
def test_in_init():
    pass
""",
                "testpkg/test_module": "def test_pass(): pass",
            }
        )

        # Run pytest collection
        result = testdir.runpytest("--collect-only", "-v")

        # Both the test in __init__.py and the test in test_module should be collected
        result.stdout.fnmatch_lines([
            "*testpkg/__init__.py::test_in_init*",
            "*testpkg/test_module.py::test_pass*",
        ])

    def test_init_with_import_error_not_collected(self, testdir):
        """
        Test that __init__.py with import errors in non-test directories
        doesn't cause collection to fail.
        """
        # Create a non-test package with an import error
        testdir.makepyfile(
            **{
                "mylib/__init__.py": "import nonexistent_module",
                "test_foo": "def test_pass(): pass",
            }
        )

        # Run pytest collection
        result = testdir.runpytest("--collect-only")

        # Should succeed and collect test_foo
        result.stdout.fnmatch_lines(["*test_foo.py*"])
        # Should not have collection errors for mylib/__init__.py
        assert "mylib" not in result.stdout.str()

    def test_init_explicitly_specified_is_collected(self, testdir):
        """
        Test that explicitly specifying __init__.py collects it regardless
        of whether the directory has test files.
        """
        # Create a package without test files
        testdir.makepyfile(
            **{
                "pkg/__init__.py": """
def test_explicit():
    pass
"""
            }
        )

        # Explicitly collect the __init__.py file
        result = testdir.runpytest("pkg/__init__.py", "--collect-only", "-v")

        # Should collect the test in __init__.py
        result.stdout.fnmatch_lines(["*pkg/__init__.py::test_explicit*"])
