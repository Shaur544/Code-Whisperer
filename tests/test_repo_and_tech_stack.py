"""
Unit tests for repository cloning and tech stack detection
"""
import pytest
from unittest.mock import patch, Mock
from clone_repo import RepoCloner
from utils.tech_stack import TechStackDetector


class TestRepoCloner:
    """Test cases for RepoCloner class."""

    @patch('clone_repo.Repo.clone_from')
    @patch('clone_repo.shutil.rmtree')
    @patch('clone_repo.Path.mkdir')
    def test_clone_repo_success(self, mock_mkdir, mock_rmtree, mock_clone):
        """Test successful repository cloning."""
        cloner = RepoCloner(destination="/tmp/repo_clone")
        cloner.clone_repo("https://github.com/user/repo.git")

        mock_clone.assert_called_once_with("https://github.com/user/repo.git", "/tmp/repo_clone", branch="main")
        mock_rmtree.assert_called_once()
        mock_mkdir.assert_called_once()

    @patch('clone_repo.Repo.clone_from')
    def test_clone_repo_failure(self, mock_clone):
        """Test repository cloning failure."""
        mock_clone.side_effect = Exception("Clone error")
        cloner = RepoCloner(destination="/tmp/repo_clone")

        with pytest.raises(Exception) as exc_info:
            cloner.clone_repo("https://invalid-url.com/repo.git")

        assert "Clone error" in str(exc_info.value)


class TestTechStackDetector:
    """Test cases for TechStackDetector class."""

    @patch('os.path.exists')
    @patch('builtins.open', create=True)
    def test_detect_python_stack(self, mock_open, mock_exists):
        """Test detection of Python stack."""
        mock_exists.side_effect = lambda x: x.endswith('requirements.txt')

        detector = TechStackDetector(repo_path="/fake/repo")
        detector.detect_python_stack()

        assert detector.stack['python'] is True

    @patch('os.path.exists')
    @patch('builtins.open', create=True)
    def test_detect_node_stack(self, mock_open, mock_exists):
        """Test detection of Node.js stack."""
        mock_exists.side_effect = lambda x: x.endswith('package.json')

        mock_open.return_value.__enter__.return_value.read.return_value = '{"dependencies": {"express": "^4.17.1"}}'

        detector = TechStackDetector(repo_path="/fake/repo")
        detector.detect_node_stack()

        assert detector.stack['node'] is True
        assert "express" in detector.stack['node_packages']

    @patch('os.path.exists')
    @patch('builtins.open', create=True)
    def test_detect_tech_stack(self, mock_open, mock_exists):
        """Test combined tech stack detection."""
        mock_exists.side_effect = lambda x: x.endswith('requirements.txt') or x.endswith('package.json')

        mock_open.return_value.__enter__.return_value.read.return_value = '{"dependencies": {"express": "^4.17.1"}}'

        detector = TechStackDetector(repo_path="/fake/repo")
        stack = detector.detect_tech_stack()

        assert stack['python'] is True
        assert stack['node'] is True
        assert "express" in stack['node_packages']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
