# The Task

I want to use [Plane](https://plane.so) as an application to build Playwright tests for to
get a better understanding of Playwright. Initially we'll write the tests in Python. Later we may
do another pass using TypeScript (don't worry about this for now).

## UI Testing

### Useful Information

* [Application documentation](https://docs.plane.so/)
* [API documentation](https://developers.plane.so/api-reference)
* `X-API-Key: plane_api_9964734cbecb4db6b238c25200686105`

### Testing Best Practices

`object = [user, project, work item, cycle, module, view, page]`

* Tests should be minimally flaky - data state shouldn't be the cause of a test failure
* Any subset of tests can be run - there are no interdependencies
* Tests can be executed in any order
* Tests are time-invariant. As `now()` keeps changing, a date / date range of an object won't
  suddenly change from past / present / future.
* The test environment can be restored to a "known state" before running a full regression
  * For full regression tests, restore the entire environment to a known state using Docker commands
    to avoid any problems with the API (or our use of it) polluting the test results.

To achieve these goals:

* Tests are responsible for their own setup/cleanup. The setup/cleanup will use the API.
* During UI testing, the API is assumed infallible. If an object is added via the API, UI tests
  should assume the object exists.
  * Update/Delete tests require setup if they are to be re-runnable without a full reset
* Times need alignment - a task expected to be in the past or future must always (within a window
  of say 5 years) be in the past/future. No test should break because `now()` moved after some
  date / date range in test data it was previously before.
* I like injecting a random string into object names to make sure I'm seeing the object I think I
  am and not a left-over from a previous test. So "Joe Tester" might be "Joe Tester 3G4A" on one
  test and "Joe Tester 884E" on the next.

### Initial UI Test Scenarios

* Create work item
  * Add title
  * Add description
  * Add priority
  * Add multiple assignees
  * Add start and due dates
  * Add multiple labels
  * Add to multiple modules
  * Assign it to a parent
  * **Use API to confirm all values are stored correctly**
* Create cycle
  * Add title
  * Add description
  * Add start and end dates
  * Add 2 work items to the cycle
  * **Use API to confirm all values are stored correctly**
* Create view
  * Add title
  * Add description
  * Filter by:
    * Priority is any of Urgent, High
    * Assignee is Admin
  * *Make sure at least 2 work items match the filter*
  * **Use API to confirm all values are stored correctly**

## API Testing

TODO.
