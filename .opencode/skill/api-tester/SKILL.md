---
name: api-tester
description: Test REST APIs, generate curl commands, debug responses, and create test cases
license: MIT
compatibility: opencode
metadata:
  category: testing
  tools: curl, httpie, postman
---

## What I do

I help with API testing and debugging:

### API Testing
- Generate curl commands
- Test REST endpoints
- Validate responses
- Check status codes
- Verify response schemas

### Request Generation
- curl commands
- HTTPie syntax
- Postman collections
- Code examples in various languages

### Debugging
- Analyze error responses
- Check request headers
- Validate authentication
- Inspect response bodies
- Identify API issues

### Test Scenarios
- Happy path testing
- Edge cases
- Error handling
- Load testing strategies
- Integration test cases

## How I work

1. **Understand the API**: Review API documentation or OpenAPI spec
2. **Design tests**: Identify test scenarios
3. **Generate requests**: Create API calls
4. **Validate responses**: Check status codes and data
5. **Report issues**: Document bugs or problems

## HTTP Methods

### GET Request
```bash
curl -X GET "https://api.example.com/users" \
  -H "Authorization: Bearer TOKEN"
```

### POST Request
```bash
curl -X POST "https://api.example.com/users" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"name": "John", "email": "john@example.com"}'
```

### PUT Request
```bash
curl -X PUT "https://api.example.com/users/123" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"name": "John Updated"}'
```

### DELETE Request
```bash
curl -X DELETE "https://api.example.com/users/123" \
  -H "Authorization: Bearer TOKEN"
```

## Response Validation

I check for:

- ✅ **Status codes** (200, 201, 204 for success)
- ✅ **Response body** (expected data structure)
- ✅ **Headers** (content-type, rate limits)
- ✅ **Performance** (response time)
- ❌ **Errors** (4xx client errors, 5xx server errors)

## When to use me

✅ **Perfect for:**
- Testing new API endpoints
- Debugging API failures
- Generating API test cases
- Creating curl commands
- Validating API responses
- Writing API documentation

❌ **Not for:**
- Load testing (use specialized tools)
- API monitoring (use monitoring services)
- API mocking (use mocking servers)
- Contract testing (use contract testing tools)

## Examples

**Test an endpoint:**
```
Test the GET /api/users endpoint
and verify it returns a list of users
```

**Debug failure:**
```
This API call is failing: [paste curl command]
Help me fix it
```

**Generate tests:**
```
Generate test cases for the user registration API
including edge cases
```

**Check response:**
```
Validate this API response matches the schema:
[paste response]
```

## Common Issues I Debug

### Authentication Errors
- Missing or invalid tokens
- Expired credentials
- Incorrect auth headers

### Client Errors (4xx)
- 400 Bad Request - Invalid input
- 401 Unauthorized - Auth failed
- 403 Forbidden - Insufficient permissions
- 404 Not Found - Resource doesn't exist
- 409 Conflict - Conflicting state

### Server Errors (5xx)
- 500 Internal Server Error
- 502 Bad Gateway
- 503 Service Unavailable
- 504 Gateway Timeout

## Test Data Generation

I can create test data for:
- User registration
- Product listings
- Order processing
- Search queries
- Filter operations

## Best Practices

### API Testing
- Test both success and failure cases
- Validate response schemas
- Check rate limiting
- Test authentication and authorization
- Verify error messages

### Security
- Never hardcode credentials
- Use environment variables for tokens
- Test with different user roles
- Validate input sanitization
- Check for sensitive data exposure

## Tools I Support

I can generate commands for:
- **curl** - Command line tool
- **HTTPie** - User-friendly CLI
- **Postman** - GUI testing
- **requests** (Python) - Code examples
- **axios** (JavaScript) - Code examples

## What I Need From You

- API endpoint URL
- HTTP method (GET, POST, etc.)
- Authentication type (Bearer token, API key, etc.)
- Request body or parameters
- Expected response
- Any error messages you're seeing
