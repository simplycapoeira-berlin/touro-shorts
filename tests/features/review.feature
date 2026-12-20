Feature: The review page: keep, reject, trim, tag and teach
  A shoot's segments, as `touro-shorts review` serves them; every change is saved to the shoot's file.

  Background:
    Given the mock shoot is on this computer
    And the review page of shoot "261218" is open

  Scenario: Every segment is shown with the shoot's numbers
    Then the review shows 2 of 2 segments
    And the review numbers say "2 segments · 1 kept · 1 rejected · 0 to review"

  Scenario Outline: Filters narrow the segments
    When they pick "<chip>" in the "<bar>" filter
    Then the review shows <n> of 2 segments

    Examples:
      | bar      | chip          | n |
      | verdicts | kept          | 1 |
      | verdicts | rejected      | 1 |
      | verdicts | to review     | 0 |
      | projects | 261218-armada | 2 |
      | projects | no project    | 0 |
      | labels   | move          | 2 |
      | labels   | fail          | 0 |
      | clips    | IMG_9002      | 2 |

  Scenario Outline: Keep and Reject toggle, and every press is saved
    When they press "<button>" on segment <n> of the review
    Then the review saves segment <n> as "<verdict>"

    Examples:
      | n | button              | verdict |
      | 2 | Keep                | keep    |
      | 1 | Reject              | reject  |
      | 1 | ✓ Kept · undo       | none    |
      | 2 | ✗ Rejected · undo   | none    |

  Scenario: A rejection with a reason becomes a lesson for every shoot
    When they write "about to fall" as the reason of segment 2
    And they tick "Avoid this in every shoot" on segment 2
    Then the lessons hold "about to fall"
    When they forget the lesson "about to fall"
    Then the lessons hold nothing

  Scenario: A lesson can be added by hand
    When they add the lesson "no loose moves"
    Then the lessons hold "no loose moves"

  Scenario Outline: Stars rate a take, and the same star again clears it
    When they press star <n> on segment 1 <times> time(s)
    Then the review saves segment 1 with "score" "<score>"

    Examples:
      | n | times | score |
      | 4 | 1     | 4     |
      | 2 | 1     | 2     |
      | 5 | 2     | none  |

  Scenario Outline: A project tag is written as a folder name
    When they tag segment 1 with the project "<typed>"
    Then the review saves segment 1 with "project" "<saved>"

    Examples:
      | typed            | saved           |
      | Armada Pulada!   | armada-pulada   |
      | 261218 armada    | 261218-armada   |
      |   meia  lua   de frente | meia-lua-de-frente |

  Scenario: A finger count asks which number Touro shows
    When they set segment 1 to show "finger count"
    Then the review saves segment 1 with "count" "1"

  Scenario: Directions for Claude are saved
    When they write "slower please" as the directions of segment 1
    Then the review saves segment 1 with "note" "slower please"

  Scenario: Best first puts the best-rated take on top
    When they press star 5 on segment 2 1 time(s)
    And they pick "best first" in the "order" filter
    Then the first segment of the review runs "0.5–0.9 s"
