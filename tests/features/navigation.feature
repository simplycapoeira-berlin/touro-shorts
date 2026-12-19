Feature: Moving around the app
  An editor finds every stage and project by its tab, its link, and the browser's back button.

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio

  Scenario Outline: Each tab opens its stage
    When they open the "<tab>" tab
    Then the page is "<page>"
    And the heading says "<heading>"

    Examples:
      | tab   | page   | heading                       |
      | Ingest | ingest | Bring a shoot into projects  |
      | Clips  | clips  | 2 project(s)                 |
      | Edits  | edits  | Every version of every edit  |
      | Share  | share  | Every short, ready to share  |
      | Jobs   | jobs   | What ran, and how it ended   |

  Scenario: A project's link survives back and forward
    When they open the "Clips" tab
    And they open the project "261218-armada"
    And they open the "Edits" tab
    And they go back
    Then the address is "#clips-261218-armada"
    And the heading says "261218-armada: 2 segment(s), 0 cut in silver"

  Scenario Outline: An unknown address falls back to Ingest
    When they go to the address "<hash>"
    Then the page is "ingest"

    Examples:
      | hash     |
      | #nothing |
      | #jobs-x  |
      | #Clips   |

  Scenario: A project that is gone shows every project
    When they go to the address "#clips-261201-gone"
    Then the page is "clips"
    And the heading says "2 project(s)"

  Scenario Outline: The theme is kept between visits
    When they pick the "<theme>" theme
    And they reload the page
    Then the "<theme>" theme is pressed

    Examples:
      | theme |
      | Light |
      | Dark  |
      | Auto  |
