Feature: Going back to where you were
  The app has its own Back button, since the installed app has no browser bar. Back returns to the
  place before, again and again, at the same scroll; Clips and Edits keep the open project.

  Background:
    Given the mock shoot is on this computer

  Scenario: Back has nowhere to go when the app opens
    Given an editor opens the studio
    Then the Back button is disabled

  Scenario Outline: Back retraces the way, one place at a time
    Given an editor opens the studio
    When they go through "<way>"
    And they press Back <n> time(s)
    Then the address is "<address>"
    And the page is "<page>"

    Examples:
      | way                                  | n | address              | page   |
      | Clips, Edits                         | 1 | #clips               | clips  |
      | Clips, project 261218-armada, Edits  | 1 | #clips-261218-armada | clips  |
      | Clips, project 261218-armada, Edits  | 2 | #clips               | clips  |
      | Clips, project 261218-armada, Edits  | 3 | #ingest              | ingest |
      | Jobs, Share, Clips                   | 2 | #jobs                | jobs   |
      | Jobs, Share, Clips                   | 3 | #ingest              | ingest |
      | Edits, project 261218-au, Clips      | 1 | #edits-261218-au     | edits  |
      | Share, Jobs, Share                   | 1 | #jobs                | jobs   |

  Scenario Outline: The Back button names the place it goes back to
    Given an editor opens the studio
    When they go through "<way>"
    Then the Back button says "<label>"

    Examples:
      | way                         | label                         |
      | Clips                       | Back to Ingest                |
      | Clips, project 261218-au    | Back to Clips                 |
      | Clips, project 261218-au, Edits | Back to Clips · 261218-au |
      | Jobs, Share                 | Back to Jobs                  |

  Scenario: Going all the way back disables Back again
    Given an editor opens the studio
    When they go through "Clips, Edits"
    And they press Back 2 time(s)
    Then the Back button is disabled

  Scenario: The browser's back and the app's Back walk the same trail
    Given an editor opens the studio
    When they go through "Clips, Edits, Jobs"
    And they go back
    And they press Back 1 time(s)
    Then the address is "#clips"

  Scenario Outline: Clips and Edits keep the open project
    Given an editor opens the studio
    When they go through "Clips, project <project>, <tab>"
    Then the address is "#<page>-<project>"
    And the "<tab>" tab is the current one

    Examples:
      | project       | tab   | page  |
      | 261218-armada | Edits | edits |
      | 261218-au     | Edits | edits |

  Scenario: All projects lets go of the open project
    Given an editor opens the studio
    When they go through "Clips, project 261218-armada, Edits"
    And they open "All projects" in the project list
    And they open the "Clips" tab
    Then the address is "#clips"

  Scenario: Back returns to the same scroll, a new page starts at the top
    Given 14 more projects with 1 versions and covers each
    And an editor opens the studio
    When they open the "Clips" tab
    And they scroll the work area down
    And they open a project card in view
    Then the work area is at the top
    When they press Back 1 time(s)
    Then the work area is where it was

  Scenario Outline: The window title and focus follow the page
    Given an editor opens the studio
    When they go through "<way>"
    Then the window title is "<title>"
    And the work area has the focus

    Examples:
      | way                          | title                                  |
      | Clips                        | Clips · Touro Shorts                   |
      | Clips, project 261218-armada | Clips · 261218-armada · Touro Shorts   |
      | Clips, project 261218-armada, Edits | Edits · 261218-armada · Touro Shorts |
      | Share                        | Share · Touro Shorts                   |

  Scenario: Back works the same in the desktop app
    When an editor opens the desktop app
    And they go through "Clips, project 261218-armada, Edits, Share"
    And they press Back 2 time(s)
    Then the address is "#clips-261218-armada"
    And the heading says "261218-armada: 2 segment(s), 0 cut in silver"

  Scenario: A friend has no Back button
    Given the Share list holds these videos
      | id     | title    | status | type  | shot       | drive | url | views |
      | au     | au steps | ready  | steps | 2026-12-08 |       |     | 0     |
    When a friend opens the shared link
    Then the Back button is not shown
