# Contributing to CDC Replicator

Thank you for your interest in contributing to the CDC Replicator project! This document provides guidelines and instructions for contributing.

## Code of Conduct

Please be respectful and constructive in all interactions. We aim to maintain a welcoming and inclusive environment.

## How to Contribute

### Reporting Bugs

Before creating a bug report:
1. Check existing issues to avoid duplicates
2. Verify the bug is reproducible
3. Collect relevant information (logs, configuration, version)

When creating a bug report, include:
- Clear, descriptive title
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Relevant logs or error messages

### Suggesting Enhancements

Enhancement suggestions are welcome! Please:
1. Check if the enhancement has been suggested before
2. Explain the use case and benefits
3. Provide examples if applicable
4. Consider implementation complexity

### Pull Requests

#### Before Starting

1. **Check existing PRs** to avoid duplicate work
2. **Open an issue** to discuss major changes
3. **Fork the repository** and create a feature branch

#### Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/SimpleCDCReplicationProject.git
cd SimpleCDCReplicationProject

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest black flake8

# Run tests
python -m unittest discover tests
```

#### Code Style

- Follow PEP 8 style guidelines
- Use meaningful variable and function names
- Add docstrings to classes and functions
- Keep functions focused and concise
- Maximum line length: 100 characters

**Format your code:**
```bash
black cdc_replicator/ tests/
flake8 cdc_replicator/ tests/ --max-line-length=100
```

#### Testing

- Write tests for new features
- Ensure existing tests pass
- Aim for high test coverage
- Include both unit and integration tests when applicable

**Run tests:**
```bash
python -m unittest discover tests -v
```

#### Commit Messages

Follow these guidelines:
- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- Limit first line to 72 characters
- Reference issues and pull requests when relevant

**Examples:**
```
Add support for schema evolution

Implement retry logic for transient failures

Fix race condition in offset persistence

Update README with installation instructions
```

#### Pull Request Process

1. **Update documentation** if needed
2. **Add tests** for new functionality
3. **Ensure all tests pass**
4. **Update CHANGELOG** if applicable
5. **Create PR** with clear description

**PR Description Template:**
```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe testing performed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] Tests added/updated
- [ ] All tests pass
```

### Areas for Contribution

#### High Priority
- Additional unit tests
- Integration tests
- Performance optimizations
- Error handling improvements
- Documentation enhancements

#### Medium Priority
- Support for more data types
- Schema change handling
- Monitoring dashboards
- Additional database support

#### Low Priority
- UI for configuration
- Advanced filtering options
- Data transformation features

## Development Guidelines

### Project Structure

```
SimpleCDCReplicationProject/
├── cdc_replicator/          # Main application code
│   ├── __init__.py
│   ├── config.py            # Configuration management
│   ├── database.py          # Database connections
│   ├── debezium.py          # CDC connector
│   ├── processor.py         # Event processing
│   └── main.py              # Application entry point
├── tests/                   # Test files
├── docs/                    # Documentation (if added)
├── requirements.txt         # Python dependencies
├── setup.py                 # Package setup
└── README.md                # Main documentation
```

### Adding New Features

1. **Design:** Think through the feature thoroughly
2. **Interface:** Define clear interfaces
3. **Implementation:** Write clean, maintainable code
4. **Testing:** Test edge cases and error conditions
5. **Documentation:** Update relevant documentation
6. **Review:** Self-review before submitting

### Adding New Dependencies

- Minimize new dependencies
- Use well-maintained packages
- Specify version constraints
- Update requirements.txt
- Document why the dependency is needed

### Documentation

- Update README.md for user-facing changes
- Update ARCHITECTURE.md for design changes
- Add docstrings to new functions/classes
- Update configuration examples if needed
- Add comments for complex logic

## Testing Guidelines

### Unit Tests

- Test individual components in isolation
- Mock external dependencies
- Test edge cases and error conditions
- Keep tests fast and focused

### Integration Tests

- Test component interactions
- Use test databases
- Clean up after tests
- Document test setup requirements

### Test Organization

```python
class TestComponentName(unittest.TestCase):
    """Test suite for ComponentName"""
    
    def setUp(self):
        """Set up test fixtures"""
        pass
    
    def tearDown(self):
        """Clean up after tests"""
        pass
    
    def test_specific_behavior(self):
        """Test specific behavior with clear name"""
        # Arrange
        # Act
        # Assert
        pass
```

## Review Process

### What Reviewers Look For

1. **Correctness:** Does the code work as intended?
2. **Tests:** Are there adequate tests?
3. **Style:** Does it follow project conventions?
4. **Documentation:** Is it well documented?
5. **Performance:** Are there obvious inefficiencies?
6. **Security:** Are there security concerns?

### Responding to Feedback

- Be open to suggestions
- Ask questions if unclear
- Make requested changes
- Mark conversations as resolved when addressed

## Release Process

Maintainers will:
1. Review and merge PRs
2. Update version numbers
3. Update CHANGELOG
4. Create release tags
5. Publish releases

## Getting Help

- Open an issue for questions
- Check existing documentation
- Review closed issues for similar problems

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Recognition

Contributors will be recognized in:
- GitHub contributors list
- Release notes for significant contributions
- CONTRIBUTORS.md file (if created)

Thank you for contributing to CDC Replicator! 🎉
