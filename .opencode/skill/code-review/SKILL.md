---
name: code-review
description: Review code for security vulnerabilities, performance issues, and best practices
license: MIT
compatibility: opencode
metadata:
  category: code-quality
  expertise: intermediate
---

## What I do

I review code changes and provide feedback on:

### Security
- SQL injection vulnerabilities
- XSS vulnerabilities
- Insecure cryptographic practices
- Missing input validation
- Authentication and authorization issues

### Performance
- Inefficient loops or algorithms
- Memory leaks
- Unnecessary database queries
- Caching opportunities
- Resource management

### Best Practices
- Naming conventions
- Code organization and structure
- Documentation completeness
- Error handling
- Testing coverage

### Style
- Consistent formatting
- Unused code or imports
- Code complexity
- Type hints and annotations

## How I work

1. **Analyze the code**: Read and understand the code structure
2. **Identify issues**: Categorize findings by severity (critical, major, minor)
3. **Provide suggestions**: Offer concrete improvements
4. **Explain reasoning**: Help you understand why changes matter

## What I need

- The code or files to review
- Context about the project (language, framework, purpose)
- Specific concerns or areas to focus on (optional)

## Output format

I provide a structured review:

```markdown
# Code Review Summary

## Critical Issues
[Security vulnerabilities that need immediate attention]

## Major Issues
[Important problems that should be addressed]

## Minor Issues
[Style and optimization suggestions]

## Positive Points
[What was done well]
```

## When to use me

✅ **Good times to use me:**
- Before merging a pull request
- After implementing a new feature
- During code refactoring
- For security audits
- When onboarding new team members

❌ **Not suitable for:**
- Live debugging (use a debugger instead)
- Syntax checking (use linters)
- Formatting code (use formatters)

## Examples

**Example prompt:**
```
Review the authentication module for security issues
```

**Example prompt:**
```
Review this PR and focus on performance optimizations in the database queries
```

**Example prompt:**
```
Do a comprehensive code review of the user registration flow
```

## Tips

- Be specific about what you want reviewed
- Provide context about the codebase
- Mention any specific standards or guidelines to follow
- If reviewing a PR, include the diff or description
