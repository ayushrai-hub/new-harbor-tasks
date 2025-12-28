# Known Issues Documentation

## Overview

This document identifies known limitations, TODOs discovered in the codebase, fragile areas, and technical debt visible in the Snorkel Terminal-Bench Tasks system. Understanding these issues is crucial for maintainers, developers, and users to make informed decisions about system usage, development priorities, and risk mitigation.

## Critical Issues

### External Dependency Risks

#### 1. Harbor Dependency on Private Repository
**Issue**: System depends on `harbor @ git+https://github.com/laude-institute/harbor.git@47852c74ec7da74016becfb80e311caf7524b185`
**Impact**: High
**Description**: Harbor is installed directly from a specific git commit on a private repository, creating several risks:
- **Single point of failure**: If the private repository becomes unavailable, task migration fails
- **Version pinning**: Fixed to specific commit, may become outdated
- **Security risk**: Dependency on external private repository
- **Maintenance burden**: Requires coordination with external team

**Mitigation**:
- Mirror Harbor dependency in public repository
- Implement fallback mechanisms for migration failures
- Regular dependency updates and security reviews
- Document alternative migration approaches

**Code Location**: `pyproject.toml` dependencies section
**Priority**: High

#### 2. Terminal-Bench Version Dependency
**Issue**: Fixed version `terminal-bench==0.2.18` with potential breaking changes
**Impact**: Medium
**Description**: System locked to specific Terminal-Bench version which may have breaking changes or security issues
**Risk Factors**:
- No version range specification
- Potential incompatibility with newer Terminal-Bench features
- Security vulnerabilities in outdated versions

**Mitigation**:
- Specify version ranges instead of exact versions
- Regular dependency updates
- Compatibility testing with newer versions

**Code Location**: `pyproject.toml` dependencies section
**Priority**: Medium

### Error Handling Limitations

#### 3. Insufficient Error Recovery in Harbor Migration
**Issue**: Harbor migration failures leave system in inconsistent state
**Code Location**: `src/snorkel_tb_tasks/tasks.py`
```python
try:
    migrate(input_path=Path("tasks") / wizard._task_id, output_path=Path("harbor_tasks"))
except Exception as e:
    print(f"Error creating task in Harbor: {e}")
finally:
    shutil.rmtree(Path("tasks") / wizard._task_id)
```
**Impact**: High
**Description**: 
- Task files removed even if migration fails, losing work
- No rollback mechanism for partial migrations
- No retry logic for transient failures
- Error messages lack actionable information

**Consequences**:
- User data loss on migration failures
- Difficult debugging due to cleanup
- Poor user experience with unclear error handling

**Mitigation**:
- Implement proper rollback mechanisms
- Add retry logic with exponential backoff
- Provide detailed error messages with resolution steps
- Consider keeping local tasks even if migration fails

**Priority**: High

#### 4. Template Directory Validation Missing
**Issue**: No validation that template directory is readable and intact
**Code Location**: `src/snorkel_tb_tasks/wizard.py`
**Impact**: Medium
**Description**: System assumes template directory exists and is readable, but doesn't validate this before attempting to use it
**Risk**: Silent failures or corrupted task generation if templates are damaged

**Mitigation**:
- Add template directory validation at startup
- Implement template integrity checks
- Provide template repair or regeneration mechanisms

**Priority**: Medium

## Security Vulnerabilities

#### 5. Hardcoded Solution Exposure Risk
**Issue**: Solution files may contain hardcoded answers visible to agents
**Impact**: High
**Description**: Solution files in tasks could potentially contain hardcoded answers that intelligent agents might discover
**Risk Factors**:
- Solution files stored in same directory as task files
- No encryption or obfuscation of solution content
- Agents could potentially read solution files if they have file system access

**Current Mitigation**:
- Solutions stored separately from task instructions
- Agents run in isolated containers

**Additional Mitigation Needed**:
- Solution file encryption or obfuscation
- External solution storage
- Runtime solution generation
- Anti-cheating validation scripts

**Priority**: High

#### 6. Wizard Configuration Security
**Issue**: Wizard configuration file may contain sensitive information
**File**: `~/.cache/terminal-bench/wizard.json`
**Impact**: Medium
**Description**: Configuration file may inadvertently store user preferences that could reveal sensitive information
**Risk Factors**:
- Configuration file not encrypted
- Potential exposure of user patterns and preferences
- Information leakage through configuration analysis

**Current Status**: Uses "anonymous" defaults, but actual user data could be stored

**Mitigation**:
- Encrypt sensitive configuration data
- Implement configuration file access controls
- Regular configuration file audits

**Priority**: Medium

## Performance Issues

#### 7. Template Processing Performance
**Issue**: Template processing may be slow for large or complex templates
**Impact**: Medium
**Description**: No optimization for template processing, which could become bottleneck
**Performance Factors**:
- File copying operations not optimized
- No caching of processed templates
- Sequential processing of template files
- No parallel processing capabilities

**Current Performance**: Acceptable for current use cases
**Scaling Concerns**: May become problematic with larger task datasets

**Mitigation**:
- Implement template caching mechanisms
- Optimize file I/O operations
- Add parallel processing for batch operations
- Monitor and profile template processing performance

**Priority**: Low (current) to Medium (future scaling)

#### 8. Validation Script Efficiency
**Issue**: Validation scripts may be inefficient for large task repositories
**Impact**: Low
**Description**: Validation scripts run sequentially and may not scale well
**Performance Characteristics**:
- Single-threaded validation
- No caching of validation results
- Repeated file system operations

**Current Performance**: Acceptable for current repository size
**Scaling Concerns**: May become slow with thousands of tasks

**Mitigation**:
- Implement parallel validation execution
- Add validation result caching
- Optimize file system operations
- Implement incremental validation

**Priority**: Low

## Functional Limitations

#### 9. Limited Template Customization
**Issue**: Template system has limited flexibility for customization
**Impact**: Medium
**Description**: Users cannot easily create custom templates or modify existing ones
**Current Limitations**:
- Fixed template structure in `template-task/`
- No template inheritance or composition
- Limited template variable substitution
- No conditional template logic

**User Impact**:
- Cannot create specialized task types easily
- Limited ability to adapt to different use cases
- Manual template modification required

**Mitigation**:
- Implement template inheritance system
- Add conditional template logic
- Support for template composition
- Provide template customization API

**Priority**: Medium

#### 10. Interactive Wizard Limitations
**Issue**: Interactive wizard has limited flexibility and error recovery
**Impact**: Medium
**Description**: Wizard cannot recover from user errors gracefully
**Limitations**:
- No undo functionality
- Limited progress saving
- No batch processing capabilities
- Difficult to modify partially completed tasks

**User Experience Issues**:
- Users must restart if they make mistakes
- No way to save progress during long wizard sessions
- Limited guidance for complex configurations

**Mitigation**:
- Implement wizard state saving and restoration
- Add undo/redo functionality
- Provide progress indicators and checkpoints
- Enable batch task creation

**Priority**: Medium

## Configuration Management Issues

#### 11. Configuration File Format Limitations
**Issue**: Wizard configuration uses simple JSON without schema validation
**Impact**: Low
**Description**: JSON configuration file lacks schema validation, allowing invalid configurations
**Problems**:
- No validation of configuration values
- Difficult to detect configuration errors
- No default value handling for missing fields
- Limited configuration options

**Current Status**: Simple configuration works but may break with invalid data

**Mitigation**:
- Implement JSON schema validation
- Add configuration file migration support
- Provide configuration validation tools
- Add configuration file documentation

**Priority**: Low

#### 12. Environment Variable Handling
**Issue**: Limited environment variable configuration options
**Impact**: Low
**Description**: System doesn't support extensive environment-based configuration
**Current Limitations**:
- Hardcoded paths and configurations
- No environment-specific settings
- Limited runtime configuration options

**Mitigation**:
- Add comprehensive environment variable support
- Implement configuration inheritance
- Support for environment-specific configurations

**Priority**: Low

## Documentation and Testing Gaps

#### 13. Incomplete Test Coverage
**Issue**: Limited test coverage for edge cases and error conditions
**Impact**: Medium
**Description**: Test suite doesn't cover all possible error conditions and edge cases
**Coverage Gaps**:
- External dependency failures not tested
- Template corruption scenarios not covered
- User input validation edge cases missing
- Performance testing not implemented

**Risk**: Undetected bugs in error conditions and edge cases

**Mitigation**:
- Add comprehensive error condition tests
- Implement chaos engineering for external dependencies
- Add performance and load testing
- Implement property-based testing

**Priority**: Medium

#### 14. Documentation Maintenance Burden
**Issue**: Documentation may become outdated with system changes
**Impact**: Medium
**Description**: No automated documentation validation or update mechanisms
**Current Challenges**:
- Manual documentation updates required
- No validation that documentation matches code
- Risk of documentation drift
- Limited automated testing of documentation examples

**Mitigation**:
- Implement documentation validation tests
- Add automated documentation generation where possible
- Create documentation review checklists
- Implement documentation linting

**Priority**: Medium

## Fragile Areas

#### 15. File System Dependencies
**Issue**: System tightly coupled to specific file system structure
**Impact**: High
**Description**: Hard-coded file paths and structures make system fragile
**Fragile Components**:
- Fixed template directory location
- Hard-coded task directory structure
- Assumed file permissions and access patterns
- Platform-specific path handling

**Fragility Factors**:
- Changes to file system structure break functionality
- Platform differences not fully handled
- No abstraction layer for file operations

**Mitigation**:
- Abstract file system operations
- Add configuration for file paths
- Implement platform-agnostic path handling
- Add file system health checks

**Priority**: High

#### 16. Terminal-Bench Framework Coupling
**Issue**: Strong coupling to Terminal-Bench framework makes system fragile
**Impact**: Medium
**Description**: Direct inheritance and tight integration with Terminal-Bench creates fragility
**Coupling Issues**:
- Direct base class inheritance
- Framework version dependencies
- Limited abstraction from framework changes
- Difficult to migrate away from framework

**Mitigation**:
- Reduce direct framework coupling
- Implement adapter pattern for framework integration
- Add framework version abstraction
- Document migration path if needed

**Priority**: Medium

## Technical Debt

#### 17. Hardcoded Values Throughout Codebase
**Issue**: Multiple hardcoded values that should be configurable
**Examples**:
- Default categories in wizard
- Template directory paths
- File naming conventions
- Validation rules

**Impact**: Medium
**Technical Debt**: Reduces maintainability and flexibility

**Areas with Hardcoded Values**:
- `src/snorkel_tb_tasks/wizard.py`: Category definitions
- `scripts_bash/validate-task-fields.sh`: Validation rules
- Template files: Fixed directory structures

**Mitigation**:
- Extract hardcoded values to configuration
- Implement proper configuration management
- Add configuration validation
- Document all configurable parameters

**Priority**: Medium

#### 18. Error Message Quality
**Issue**: Error messages lack actionable information and context
**Impact**: Medium
**Description**: Error messages are often generic and don't provide clear resolution steps
**Examples**:
- "Error creating task in Harbor: [specific error]"
- Generic file not found messages
- Validation errors without context

**User Experience Impact**: Difficult troubleshooting and support burden

**Mitigation**:
- Implement detailed error messages with context
- Add error codes and documentation
- Provide resolution steps in error messages
- Implement error message internationalization

**Priority**: Medium

#### 19. Code Duplication
**Issue**: Some code duplication exists in validation scripts and Python code
**Impact**: Low
**Description**: Similar validation logic duplicated across scripts
**Examples**:
- Field validation logic in multiple scripts
- Common utility functions duplicated
- Similar error handling patterns

**Mitigation**:
- Extract common functionality to shared modules
- Implement proper code reuse
- Add code duplication detection
- Refactor to eliminate duplication

**Priority**: Low

## Performance Bottlenecks

#### 20. I/O Operations Optimization Needed
**Issue**: Multiple sequential I/O operations could be optimized
**Impact**: Low to Medium
**Description**: Current implementation doesn't optimize for I/O performance
**Bottlenecks**:
- Sequential file operations
- Multiple file system calls for similar operations
- No caching of frequently accessed files
- Inefficient directory traversal

**Current Performance**: Acceptable for current usage patterns
**Future Concerns**: May become bottleneck with scale

**Mitigation**:
- Implement I/O operation batching
- Add caching for frequently accessed files
- Optimize directory traversal algorithms
- Add I/O performance monitoring

**Priority**: Low

## Deprecated or Legacy Code

#### 21. Legacy Template Format Support
**Issue**: System may have legacy template format dependencies
**Impact**: Low
**Description**: Templates may contain legacy code or deprecated patterns
**Current Status**: No explicit legacy code identified, but template system could benefit from modernization

**Mitigation**:
- Audit templates for deprecated patterns
- Implement template versioning
- Add template migration tools
- Document template evolution path

**Priority**: Low

## Future Considerations

### Scalability Concerns
- **Task Repository Growth**: System may not scale efficiently to thousands of tasks
- **Concurrent User Support**: Limited support for multiple concurrent users
- **Distributed Deployment**: Current design assumes single-machine deployment

### Integration Challenges
- **External System Integration**: Limited integration capabilities with external systems
- **API Extensibility**: Current CLI-first design limits API integration options
- **Plugin Architecture**: No plugin system for extensibility

### Long-term Maintenance
- **Dependency Management**: External dependencies require ongoing maintenance
- **Configuration Complexity**: Configuration may become overly complex over time
- **Documentation Sustainability**: Documentation maintenance burden may increase

## Recommendations

### Immediate Actions (High Priority)
1. **Fix Harbor migration error handling** - Implement proper rollback and retry mechanisms
2. **Address external dependency risks** - Mirror Harbor dependency and add fallbacks
3. **Improve file system robustness** - Add validation and abstraction layers

### Short-term Improvements (Medium Priority)
4. **Enhance error messaging** - Add detailed, actionable error messages
5. **Improve test coverage** - Add tests for error conditions and edge cases
6. **Address security vulnerabilities** - Implement solution file protection
7. **Add configuration validation** - Prevent invalid configurations

### Long-term Enhancements (Low Priority)
8. **Optimize performance** - Add caching and batch processing
9. **Improve template system** - Add flexibility and customization options
10. **Reduce technical debt** - Extract hardcoded values and eliminate duplication

## Monitoring and Maintenance

### Regular Review Checklist
- [ ] Review external dependency status and security
- [ ] Update validation rules based on new use cases
- [ ] Audit configuration files for security issues
- [ ] Review performance metrics and identify bottlenecks
- [ ] Update documentation to match system changes
- [ ] Test error handling with various failure scenarios

### Metrics to Monitor
- **Task Creation Success Rate**: Target >95%
- **Migration Failure Rate**: Monitor and investigate failures
- **Validation Performance**: Track validation script execution times
- **User Error Rates**: Monitor common user mistakes and improve UX
- **External Dependency Health**: Track availability and performance

This comprehensive known issues documentation provides a roadmap for improving system reliability, security, and maintainability while identifying areas that require immediate attention and long-term planning.
