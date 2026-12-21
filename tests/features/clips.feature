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

  Scenario: Each segment says whether it is in effect for the edits Claude makes
    When they open the project "261218-armada"
    Then the page shows "1 kept: in effect for edits · 1 rejected · 0 not reviewed · 1 kept but not cut into silver yet"
    And segment 1 is "Kept, not cut into silver yet"
    And segment 2 is "Rejected"
    When they press "Cut silver"
    Then segment 1 is "In effect for edits"

  Scenario: Every segment shows what Claude annotated, to talk about it
    Given Claude flagged segment 1 "about to fall", rated it 3 and noted "lands late"
    When they reload the page
    And they open the project "261218-armada"
    Then segment 1 shows the annotations "armada, 261218-armada, Claude: 3★ ok, Claude suggests reject, ⚑ about to fall"
    And the page shows "Note: lands late"

  Scenario Outline: Changing a segment saves it, cuts silver again and says what is in effect
    When they open the project "261218-armada"
    And they set segment <n> to <start> to <end> as "<verdict>"
    Then the status says "<status>"
    And the heading says "261218-armada: 2 segment(s), <pieces> cut in silver"
    And segment <n> reports "<status>"

    Examples:
      | n | start | end | verdict | status                                                                          | pieces |
      | 1 | 0.2   | 0.8 | keep    | saved: IMG_9002.MOV 0.2–0.8 s kept, in silver as IMG_9002-0.2-0.8.mp4: edits may use it | 1      |
      | 2 | 0.1   | 0.9 | keep    | saved: IMG_9002.MOV 0.1–0.9 s kept, in silver as IMG_9002-0.1-0.9.mp4: edits may use it | 2      |
      | 2 | 0.1   | 0.9 | reject  | saved: IMG_9002.MOV 0.1–0.9 s rejected, not in silver: edits won't use it      | 1      |

  Scenario: The handles pick the range on the clip, from the keyboard too
    When they open the project "261218-armada"
    And they move the start of segment 1 by 2 step(s) with the "ArrowRight" key
    Then segment 1 runs from 0.3 to 0.6
    And segment 1 reports "Not saved yet: 0.3 s–0.6 s keep"
    When they press "Save" on segment 1
    Then segment 1 reports "saved: IMG_9002.MOV 0.3–0.6 s kept"
    And the shoot holds segment 1 as 0.3 to 0.6 "keep"

  Scenario: Dragging a handle changes the range, and Undo puts it back
    When they open the project "261218-armada"
    And they drag the end of segment 1 to the left
    Then segment 1 reports "Not saved yet"
    When they press "Undo changes" on segment 1
    Then segment 1 runs from 0.1 to 0.6
    And the Save of segment 1 says "Saved" and is disabled

  Scenario: A segment nobody reviewed is saved only once it is kept or rejected
    Given the shoot has a segment of 0.2 to 0.4 that nobody reviewed
    When they reload the page
    And they open the project "261218-armada"
    Then segment 3 is "Not reviewed yet"
    And the Save of segment 3 says "Keep or reject first" and is disabled

  Scenario: Pressing Cut silver twice in a hurry still cuts it once
    When they open the project "261218-armada"
    And they double-click "Cut silver"
    Then the status says "silver: 261218-armada (1 pieces, 1 cut now)"
    And the silver layer holds "261218-armada/IMG_9002-0.1-0.6.mp4, 261218-armada/segments.json"

  Scenario: Rejecting the last kept segment empties its silver
    When they open the project "261218-armada"
    And they press "Cut silver"
    And they set segment 1 to 0.1 to 0.6 as "reject"
    Then the status says "saved: IMG_9002.MOV 0.1–0.6 s rejected, not in silver: edits won't use it"
    And the silver layer holds "261218-armada/segments.json"
    And the heading says "261218-armada: 2 segment(s), 0 cut in silver"

  Scenario: A project with no kept segments says what to do first
    When they open the project "261218-au"
    And they press "Cut silver"
    Then the error says "Cutting the kept segments into silver didn't work"
    And the error says "261218-au has no kept segments yet: annotate and review its clips first"

  Scenario: A segment that ends before it starts can't be saved
    When they open the project "261218-armada"
    And they type segment 1 as 0.8 to 0.2 and "keep"
    Then segment 1 reports "The end (0.2 s) must come after the start (0.8 s)"
    And the Save of segment 1 says "Save" and is disabled

  Scenario: A save over a segment that changed elsewhere is refused, and nothing is lost
    When they open the project "261218-armada"
    And they type segment 1 as 0.2 to 0.5 and "keep"
    And Claude changes segment 1 to 0.3 to 0.7 meanwhile
    And they press "Save" on segment 1
    Then the error says "IMG_9002.MOV 0.1–0.6 s was changed elsewhere since you opened it"
    And segment 1 reports "It was changed elsewhere to 0.3 s–0.7 s keep since you started: your change is kept here"
    And segment 1 runs from 0.2 to 0.5
    And the shoot holds segment 1 as 0.3 to 0.7 "keep"
    When they press "Save" on segment 1
    Then segment 1 reports "saved: IMG_9002.MOV 0.2–0.5 s kept"

  Scenario: The next step that works closes the red box
    When they open the project "261218-armada"
    And they type segment 1 as 0.2 to 0.5 and "keep"
    And Claude changes segment 1 to 0.3 to 0.7 meanwhile
    And they press "Save" on segment 1
    And they press "Cut silver"
    Then no error is shown

  Scenario: A user labels a segment and tags it; a new tag joins the shared list
    When they open the project "261218-armada"
    Then segment 1 offers the tags "clean, cut-off, nego, shaky, touro"
    When they label segment 1 "fun to camera"
    And they tag segment 1 "Ginga fake"
    And they tag segment 1 "touro"
    Then segment 1 is tagged "ginga-fake, touro"
    And segment 1 reports "saved: IMG_9002.MOV 0.1–0.6 s is fun · ginga-fake · touro"
    And the shoot holds segment 1 labelled "fun" with the tags "ginga-fake, touro"
    And the tag list holds "ginga-fake"
    And segment 1 offers the tags "clean, cut-off, nego, shaky"

  Scenario: Removing a tag saves at once
    When they open the project "261218-armada"
    And they tag segment 1 "clean"
    And they press "Remove the tag clean" on segment 1
    Then segment 1 is tagged ""
    And the shoot holds segment 1 labelled "move" with the tags ""
