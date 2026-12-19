Feature: Ingest, bringing a shoot into projects (bronze)

  Scenario Outline: The Projectify button counts the inbox
    Given the mock shoot is on this computer
    And the inbox holds <clips> clip(s)
    And an editor opens the studio
    Then the Projectify button says "<button>"

    Examples:
      | clips | button                 |
      | 0     | The inbox is empty     |
      | 1     | Projectify 1 clip(s)   |
      | 3     | Projectify 3 clip(s)   |

  Scenario Outline: Dropping clips adds them to the inbox and asks Claude about them
    Given the mock shoot is on this computer
    And an editor opens the studio
    When they drop the files "<files>" on the page
    Then the inbox shows "IMG_9001.MOV, <files>"
    And the chat shows "I just added"

    Examples:
      | files                      |
      | IMG_9500.MOV, IMG_9501.mp4 |
      | roda final.m4v             |
      | Aú de frente.MOV           |

  Scenario Outline: A file the inbox refuses is explained in the chat
    Given the mock shoot is on this computer
    And an editor opens the studio
    When they drop the files "<file>" on the page
    Then the chat shows "<why>"

    Examples:
      | file         | why                                   |
      | notes.txt    | only .mov/.mp4/.m4v clips             |
      | IMG_9001.MOV | bronze/inbox/IMG_9001.MOV is already in the inbox |

  Scenario: Without a store the Store card asks for the folder, and then the app works in it
    Given the mock shoot is on this computer
    And this computer has no store yet
    And an editor opens the studio
    Then the Store card says "Not found yet"
    When they pick the store's folder
    Then the Store card names the store
    And the inbox shows "IMG_9001.MOV"
