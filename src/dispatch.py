"""Pluggable dispatch rules. A rule maps a waiting job to a sort key; the smallest key goes first.

edf_fcfs      (baseline): departure jobs ordered by departure deadline; an arrival job gets the
              effective deadline  release + arrival_target_wait  (set when the job is created),
              so arrivals and departure jobs interleave in one deadline order.
fcfs          (variant):  ordered by the time the job became available.
arrivals_first (extra):   arrival-origin jobs always before departure jobs, then EDF.
"""


def edf_fcfs(job):
    return (job.prio_deadline, job.release, job.id)


def fcfs(job):
    return (job.release, job.id)


def arrivals_first(job):
    return (0 if job.origin == "arr" and not job.deferred else 1, job.prio_deadline, job.id)


RULES = {"edf_fcfs": edf_fcfs, "fcfs": fcfs, "arrivals_first": arrivals_first}
