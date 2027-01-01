# The work item

I want to use [Plane](https://plane.so) as an application to build Playwright tests for to
get a better understanding of Playwright. Initially we'll write the tests in Python. Later we may
do another pass using TypeScript (don't worry about this for now).

## UI Testing

### Useful Information

* [Application documentation](https://docs.plane.so/)
* [API documentation](https://developers.plane.so/api-reference)

### Testing Best Practices

**NOTE**: The infrastructure for these best practices should largely be in place now. Continue to
follow these going forward.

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

* Tests should use a Page Object Model pattern to make tests easier to read and DRYer. An example
  is [work_items.py](./src/plane_ui_tests/work_items.py)'s support for
  [test_work_item.py](./tests/test_work_item.py).
* Tests are responsible for their own setup/cleanup. The setup/cleanup will use the API.
* During UI testing, the API is assumed infallible. If an object is added via the API, UI tests
  should assume the object exists.
  * Update/Delete tests require setup if they are to be re-runnable without a full reset
* Times need alignment - a work item expected to be in the past or future must always (within a window
  of say 5 years) be in the past/future. No test should break because `now()` moved after some
  date / date range in test data it was previously before.
* Inject a random string into object names to make sure the correct object is being observed
  and not a left-over from a previous test. So "Joe Tester" might be "Joe Tester 3G4A" for one
  test and "Joe Tester 884E" on the next.

### Completed UI Test Scenarios

#### Phase 1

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

#### Phase 2

WI = work item

* Simulate sprint activities in WI tab
  * Arrange: Create WIs on a backlog that are:
    * assigned to the current sprint (that is, a cycle that includes today's date)
    * assigned to the active user
    * has a due date after TODAY but within the cycle
  * TEST: In board layout:
    * Act: Drag and Drop a WI into the `Todo` column
    * Assert: State changes to `Todo`
    * Assert: The API confirms the change
  * TEST: repeat in list layout
  * TEST: In board layout
    * Act: Change a state:`Backlog` WI to state:`In Progress` on the WI card
    * Assert: The card jumps to the `In Progress` column on the board
    * Assert: The API confirms the change
  * TEST: repeat in list layout
  * TEST: on the calendar layout
    * Act: click on a WI on the calendar. On the pop out panel, change the due date to another
      date in the same month
    * Assert: The WI jumps to the new date on the calendar
    * Assert: The API confirms the change
  * TEST: In each of the 4 views
    * Act: click a WI. Add a comment in the comment box. Type [enter]
    * Assert: A completed comment box appears
    * Assert: The API confirms the change

#### Phase 3

Responsive layout. See [Screen sizes](./README.md#screen-sizes) for the screens and what is
expected on each.

* TEST: On a phone, tablet portrait, tablet landscape and desktop screen
  * Assert: The sidebar is open or collapsed, as expected, on the first visit
  * Assert: The layout picker is tabs or a menu, and offers the expected layouts
  * Assert: List rows are stacked or on a single line
  * Assert: An open work item takes up the full or half width
  * Assert: Calendar work items are in the day cells or below the calendar
  * Assert: The main controls of the work items, cycles and views pages are not cut off
  * Assert: The user menu button is not cut off
* TEST: On the phone and both tablet screens
  * Act: Create a WI with a title and priority
  * Act: Switch to the board layout and change a WI's state on its card
  * Act: Open a WI from the list and add a comment
  * Assert: The API confirms each change

## API Testing

TODO.
