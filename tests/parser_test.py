"""
Unit tests for parser and chunking functionality
"""
import pytest
from unittest.mock import Mock
from utils.parser import CodeParser, IntelligentChunker


class TestCodeParser:
    """Test cases for CodeParser class."""

    def test_extract_python_entities(self):
        """Test extracting Python function and class entities."""
        code = '''
        import os

        def foo():
            """Example function"""
            pass

        class Bar:
            """Example class"""
            def method(self):
                pass
        '''

        parser = CodeParser()
        entities = parser.extract_python_entities(code)

        assert len(entities) == 2
        assert entities[0].type == 'FunctionDef'
        assert entities[0].name == 'foo'
        assert 'def foo():' in entities[0].code
        assert 'Example function' in entities[0].docstring

        assert entities[1].type == 'ClassDef'
        assert entities[1].name == 'Bar'
        assert 'class Bar' in entities[1].code
        assert 'Example class' in entities[1].docstring

    def test_extract_js_entities(self):
        """Test extracting JS function and class entities."""
        code = '''
        function foo() {
            // Example function
        }

        class Bar {
            constructor() {}
        }
        '''

        parser = CodeParser()
        entities = parser.extract_js_entities(code)

        assert len(entities) == 2
        assert entities[0].type == 'Function'
        assert entities[0].name == 'foo'
        assert 'function foo()' in entities[0].code

        assert entities[1].type == 'Class'
        assert entities[1].name == 'Bar'
        assert 'class Bar' in entities[1].code


class TestIntelligentChunker:
    """Test cases for IntelligentChunker class."""

    def test_chunk_code_simple(self):
        """Test simple chunking mechanism."""
        code = 'a' * 1050

        chunker = IntelligentChunker(max_chunk_size=1000)
        chunks = chunker.chunk_code(code, preserve_structure=False)

        assert len(chunks) == 2
        assert chunks[0]['size'] == 1000
        assert chunks[1]['size'] == 50

    def test_chunk_code_structured(self):
        """Test chunking mechanism with structure preservation."""
        code = '''
        # Comment
        def foo():
            pass

        # Comment
        def bar():
            pass
        '''

        chunker = IntelligentChunker(max_chunk_size=20, overlap=0)
        chunks = chunker.chunk_code(code, preserve_structure=True)

        assert len(chunks) == 3  # Should break at comment and defs

    def test_is_good_break_point(self):
        """Test function to determine good break points in the code."""
        chunker = IntelligentChunker()

        assert chunker._is_good_break_point('def foo():', 0, [])
        assert chunker._is_good_break_point('import os', 0, [])
        assert chunker._is_good_break_point('// comment', 0, [])
        assert not chunker._is_good_break_point('print("hello")', 0, [])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
