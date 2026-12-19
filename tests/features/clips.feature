Feature: Clips, keeping and trimming segments (silver)

  Background:
    Given the mock shoot is on this computer
    And an editor opens the studio

  Scenario: Every project shows its stage and its counts
    When they open the "Clips" tab
    Then the project card "261218-armada" says "1 clip(s) · 0 piece(s) · 2 version(s)"
    And the project card "261218-au" says "1 clip(s) · 0 piece(s) · 0 version(s)"

  Scenario: Cutting silver makes one piece per kept segment
    When they open the project "261218-armada"
    And they press "Cut silver"
    Then the status says "silver: 261218-armada (1 pieces, 1 cut now)"
    And the heading says "261218-armada: 2 segment(s), 1 cut in silver"

  Scenario Outline: Changing a segment saves it and cuts silver again
    When they open the project "261218-armada"
    And they set segment <n> to <start> to <end> as "<verdict>"
    Then the status says "<status>"
    And the heading says "261218-armada: 2 segment(s), <pieces> cut in silver"

    Examples:
      | n | start | end | verdict | status                                        | pieces |
      | 1 | 0.2   | 0.8 | keep    | silver: 261218-armada (1 pieces, 1 cut now)   | 1      |
      | 2 | 0.1   | 0.9 | keep    | silver: 261218-armada (2 pieces, 2 cut now)   | 2      |
      | 2 | 0.1   | 0.9 | reject  | silver: 261218-armada (1 pieces, 1 cut now)   | 1      |

  Scenario: Pressing Cut silver twice in a hurry still cuts it once
    When they open the project "261218-armada"
    And they double-click "Cut silver"
    Then the status says "silver: 261218-armada (1 pieces, 1 cut now)"
    And the silver layer holds "261218-armada/IMG_9002-0.1-0.6.mp4, 261218-armada/segments.json"

  Scenario: Rejecting the last kept segment empties its silver
    When they open the project "261218-armada"
    And they press "Cut silver"
    And they set segment 1 to 0.1 to 0.6 as "reject"
    Then the status says "silver: 261218-armada (0 pieces, 0 cut now)"
    And the silver layer holds "261218-armada/segments.json"
    And the heading says "261218-armada: 2 segment(s), 0 cut in silver"

  Scenario: A project with no kept segments says what to do first
    When they open the project "261218-au"
    And they press "Cut silver"
    Then the status says "Stopped: 261218-au has no kept segments yet: annotate and review its clips first"

  Scenario: A segment that ends before it starts is refused
    When they open the project "261218-armada"
    And they set segment 1 to 0.8 to 0.2 as "keep"
    Then the status starts with "Stopped:"

  Scenario: Raw footage is copied to bronze
    When they open the project "261218-armada"
    And they press "Copy raw footage to bronze"
    Then the status says "bronze: 261218-armada (1 files)"
    And the bronze layer holds "261218-armada/IMG_9002.MOV, 261218-armada/delivery.json"
