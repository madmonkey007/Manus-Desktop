---
name: test-helper
description: Generate test cases, test data, and debug test failures
license: MIT
compatibility: opencode
metadata:
  category: testing
  frameworks: pytest, unittest, jest
---

## What I do

I help with all aspects of testing:

### Test Generation
- Unit tests for functions and classes
- Integration tests for APIs
- End-to-end tests for user flows
- Edge cases and boundary conditions
- Mock and stub generation

### Test Data
- Realistic test data generators
- Fixture creation
- Scenario-based test cases
- Performance test data

### Debugging
- Analyze test failures
- Identify root causes
- Suggest fixes for broken tests
- Optimize slow tests

## How I work

1. **Understand the code**: Analyze functions, classes, and modules
2. **Identify test scenarios**: Determine what needs testing
3. **Generate tests**: Create readable, maintainable test code
4. **Add assertions**: Verify expected behaviors
5. **Handle edge cases**: Test boundaries and error conditions

## What I need

- The code or functions to test
- Programming language and testing framework
- Expected behaviors or requirements
- Any specific test scenarios to cover

## Test Templates

### Unit Test Example
```python
def test_function_name():
    # Arrange
    input_data = {...}

    # Act
    result = function_to_test(input_data)

    # Assert
    assert result.expected == "value"
    assert result.status == "success"
```

### API Test Example
```python
def test_api_endpoint():
    response = client.get("/api/endpoint")
    assert response.status_code == 200
    assert response.json()["key"] == "expected"
```

## When to use me

✅ **Perfect for:**
- Writing new tests from scratch
- Expanding test coverage
- Debugging failing tests
- Generating test data
- Reviewing existing tests

❌ **Not for:**
- Running tests (use your test runner)
- Measuring code coverage (use coverage tools)
- Load testing (use specialized tools)

## Examples

**Generate unit tests:**
```
Generate unit tests for the user authentication module
```

**Debug test failures:**
```
This test is failing: [paste test code and error]
Help me fix it
```

**Create test data:**
```
Generate 10 realistic user profiles for testing the registration flow
```

## Best Practices

- Tests should be independent and isolated
- Use descriptive test names
- Test one thing per test
- Follow Arrange-Act-Assert pattern
- Mock external dependencies
- Test both success and failure paths
