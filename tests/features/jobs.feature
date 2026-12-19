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

  Scenario Outline: Archiving previews, copies, or copies and frees the layer
    When they open the "Jobs" tab
    And they set the archive to "<name>", layer "<layer>", project "<project>", shot from "<from>" to "<to>"
    And they press "<button>"
    Then the status says "<status>"
    And the archive layer holds "<archived>"
    And the gold layer holds "<gold>"

    Examples:
      | name | layer | project       | from   | to     | button          | status                                     | archived                                                                                     | gold |
      | A    | all   |               |        |        | Preview         | archive A: 5 files, 0.00 GB from 2 project(s) |                                                                                            | 261218-armada/armada-hook-v1.mp4, 261218-armada/armada-hook-v2.mp4, 261218-armada/armada-hook-cover-v1.jpg |
      | A    | gold  | 261218-armada |        |        | Archive a copy  | archive A: 3 files, 0.00 GB, verified      | A/gold/261218-armada/armada-hook-v1.mp4, A/gold/261218-armada/armada-hook-v2.mp4, A/gold/261218-armada/armada-hook-cover-v1.jpg | 261218-armada/armada-hook-v1.mp4, 261218-armada/armada-hook-v2.mp4, 261218-armada/armada-hook-cover-v1.jpg |
      | 2026 | bronze |              | 261218 | 261218 | Archive a copy  | archive 2026: 2 files, 0.00 GB, verified   | 2026/bronze/261218-armada/IMG_9002.MOV, 2026/bronze/261218-au/IMG_9003.MOV                   | 261218-armada/armada-hook-v1.mp4, 261218-armada/armada-hook-v2.mp4, 261218-armada/armada-hook-cover-v1.jpg |

  Scenario: Archiving and removing from the layer needs a second press
    When they open the "Jobs" tab
    And they set the archive to "A", layer "gold", project "261218-armada", shot from "" to ""
    And they press "Archive and remove from the layer"
    Then the gold layer holds "261218-armada/armada-hook-v1.mp4, 261218-armada/armada-hook-v2.mp4, 261218-armada/armada-hook-cover-v1.jpg"
    When they press "Press again to remove"
    Then the status says "archive A: 3 files, 0.00 GB, verified, removed from the layer"
    And the gold layer holds ""
    And the page shows "In the store: A."
