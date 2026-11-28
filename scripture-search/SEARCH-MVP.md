# Experimental hybrid search

This is a local experiment, not a validated production search service. The keyword index uses draft passages. The meaning index groups adjacent passages and keeps each component's exact source byte offsets and checksum. Meaning search uses the local Voyage 4 Nano model. Source files are unchanged.

The initial corpus export covered 1,329 published source files and excluded two identified source/title mismatches. It generated 1,568,943 draft passages. The main meaning build grouped these into 349,726 groups: 349,396 were embedded directly and 330 oversized groups were split for a separate append run. Check the run checkpoints for actual completion; counts do not prove verse or commentary boundaries.

A small source-linked example search successfully returned both keyword and meaning results. In full-collection checks, the expected Gita passage ranked first and fifth for two exact Sanskrit queries in keyword search; meaning search placed the second at rank six. The expected passages for two English meaning questions were not in the top 20 meaning results. These exploratory checks are not an accuracy benchmark. Results can include notes and improperly separated commentary. The fusion matches a grouped meaning result to a keyword passage when the passage is one of its recorded components.

The generated data and local databases are not checked into Git. The files under this directory are experimental, and an index snapshot and deployment destination have not yet been selected. Do not treat a checkpoint as a published release. The source catalogue, source hashes, parser version, embedding model, and exact code revision should accompany any future snapshot.
