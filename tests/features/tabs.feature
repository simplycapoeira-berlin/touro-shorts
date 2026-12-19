Feature: Switching between the stage tabs
  Every tab opens from every other tab, in the studio and in the desktop app, also with a project open.

  Background:
    Given the mock shoot is on this computer

  Scenario Outline: From one tab to another in the studio
    Given an editor opens the studio
    When they open the "<from>" tab
    And they open the "<to>" tab
    Then the page is "<page>"
    And the "<to>" tab is the current one
    And the work area shows the "<page>" stage

    Examples:
      | from   | to     | page   |
      | Ingest | Clips  | clips  |
      | Ingest | Edits  | edits  |
      | Ingest | Share  | share  |
      | Ingest | Jobs   | jobs   |
      | Clips  | Ingest | ingest |
      | Clips  | Edits  | edits  |
      | Clips  | Share  | share  |
      | Clips  | Jobs   | jobs   |
      | Edits  | Ingest | ingest |
      | Edits  | Clips  | clips  |
      | Edits  | Share  | share  |
      | Edits  | Jobs   | jobs   |
      | Share  | Ingest | ingest |
      | Share  | Clips  | clips  |
      | Share  | Edits  | edits  |
      | Share  | Jobs   | jobs   |
      | Jobs   | Ingest | ingest |
      | Jobs   | Clips  | clips  |
      | Jobs   | Edits  | edits  |
      | Jobs   | Share  | share  |

  Scenario Outline: From one tab to another in the desktop app
    When an editor opens the desktop app
    And they open the "<from>" tab
    And they open the "<to>" tab
    Then the page is "<page>"
    And the "<to>" tab is the current one
    And the work area shows the "<page>" stage

    Examples:
      | from   | to     | page   |
      | Ingest | Clips  | clips  |
      | Ingest | Edits  | edits  |
      | Ingest | Share  | share  |
      | Ingest | Jobs   | jobs   |
      | Clips  | Ingest | ingest |
      | Clips  | Edits  | edits  |
      | Clips  | Share  | share  |
      | Clips  | Jobs   | jobs   |
      | Edits  | Ingest | ingest |
      | Edits  | Clips  | clips  |
      | Edits  | Share  | share  |
      | Edits  | Jobs   | jobs   |
      | Share  | Ingest | ingest |
      | Share  | Clips  | clips  |
      | Share  | Edits  | edits  |
      | Share  | Jobs   | jobs   |
      | Jobs   | Ingest | ingest |
      | Jobs   | Clips  | clips  |
      | Jobs   | Edits  | edits  |
      | Jobs   | Share  | share  |

  Scenario Outline: From one tab to another in a big desktop app, quickly
    Given 14 more projects with 10 versions and covers each
    When an editor opens the desktop app
    And they open the "<from>" tab
    And they open the "<to>" tab
    Then the page is "<page>"
    And the "<to>" tab is the current one

    Examples:
      | from  | to     | page   |
      | Edits | Clips  | clips  |
      | Edits | Ingest | ingest |
      | Share | Clips  | clips  |
      | Clips | Edits  | edits  |

  Scenario Outline: An older touro-shorts folder still shows every tab, and says to update it
    Given the touro-shorts folder on this computer is older than the app
    When an editor opens the desktop app
    And they open the "<from>" tab
    And they open the "<to>" tab
    Then the page is "<page>"
    And the work area shows the "<page>" stage
    And the status says "The touro-shorts folder on this computer is older than this app: update it (git pull), then move its data into the store (touro-shorts migrate)."

    Examples:
      | from   | to     | page   |
      | Edits  | Clips  | clips  |
      | Ingest | Clips  | clips  |
      | Clips  | Edits  | edits  |
      | Edits  | Jobs   | jobs   |
