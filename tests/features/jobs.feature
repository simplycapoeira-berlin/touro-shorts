Feature: Jobs, the platform's history

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio

  Scenario: An empty history says so
    When they open the "Jobs" tab
    Then the page shows "No jobs yet."

  Scenario Outline: Every step from the app is in the history, done or failed
    When they open the project "<project>"
    And they press "<button>"
    And they open the "Jobs" tab
    Then the newest job is "<job>" for "<args>" and "<status>"

    Examples:
      | project       | button                     | job   | args                 | status |
      | 261218-armada | Cut silver                 | slice | 261218-armada        | done   |
      | 261218-au     | Cut silver                 | slice | 261218-au            | failed |
      | 261218-au     | Copy raw footage to bronze | push  | 261218-au bronze     | done   |
