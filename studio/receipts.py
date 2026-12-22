"""The receipts of the Loose Change (style `receipt`, 2026-12-21): what a sung line costs, itemised.

    RECEIPTS[moment id in studio/punchlines.json] = [[(what, how much), ...], ...]

A shop receipt prints a small bad day one item a beat; the TOTAL is the sung line. Rules (tests/test_receipt.py): three
or four items, `what` at most 19 characters and `how much` at most 8 (they share one row of a 28-character till roll),
lower case, sums that add up, no asks, no band or song name, nobody real. Dry, specific, and never a joke explained."""
WIDE, WHAT, HOW = 28, 19, 8
RECEIPTS = {
    'evil-close-quarters.1': [[('8 hour shift', '+124.00'), ('ride there', '-38.00'), ('cover', '-20.00'), ('one drink', '-19.00')]],
    'evil-close-quarters.2': [[('library coffee', 'x4'), ('hours slept', '0'), ('linked lists', 'still no'), ('exam', '9:00am')]],
    'evil-close-quarters.4': [[('parked', '4 min'), ('meter app', 'error'), ('ticket', '65.00'), ('on hold', '52 min')]],
    'fixation.1': [[('in bed', '11:04pm'), ('that thing in 2016', 'x1'), ('my heartbeat', 'loud'), ('asleep', '4:51am')]],
    'fixation.2': [[('gym membership', '49.99'), ('visits, december', '0'), ('winter coat', '180.00'), ('times worn', '1')]],
    'fixation.3': [[('texts unread', '47'), ('laundry', 'day 9'), ('songs started', '31'), ('songs finished', '0')]],
    'full-ride.1': [[('large pizza', '18.99'), ('people', '6'), ('slices', '8'), ('chairs', '2')]],
    'full-ride.3': [[('electric bill', '214.00'), ('thermostat', '68'), ('roommate, hoodie', 'x2'), ('votes to change it', '1 of 4')]],
    'full-ride.4': [[('told him', 'x1'), ('he nodded', 'x1'), ('did it anyway', 'x1'), ('ice pack', '6.49')]],
    'hair-of-the-dog.1': [[('last night', '96.40'), ('water', '0'), ('egg and cheese', '6.50'), ('one more beer', '5.00')]],
    'hair-of-the-dog.2': [[('running shoes', '140.00'), ('miles planned', '5'), ('miles run', '0.8'), ('sat on a curb', 'x1')]],
    'myth-of-sisyphus.1': [[('paper due', '11:59pm'), ('time now', '11:20pm'), ('pages needed', '12'), ('pages written', 'title')]],
    'myth-of-sisyphus.2': [[('to-do list', '14'), ('done', '1'), ('the 1', 'the list')]],
    'notta-problem.1': [[('dates', '0'), ('kisses', '0'), ('texts', '1,204'), ('sad playlists', '3')]],
    'notta-problem.3': [[('wyd, 2:11am', 'x1'), ('my reply', '1 min'), ('their reply', '3 days'), ('times this month', '4')]],
    'prologue.1': [[('laptop', '1,299.00'), ('plugins', '840.00'), ('streams this month', '61'), ('earned', '0.24')]],
    'prologue.2': [[('tuition, per class', '212.00'), ('alarms set', '6'), ('alarms heard', '0'), ('blankets', '3')]],
    'prologue.4': [[('first dates', '7'), ('second dates', '1'), ('dating app, monthly', '29.99'), ('ghosted by', '6')]],
    'silver-and-gold.2': [[('new friends', '4'), ('old friends', '3'), ('group chats muted', '11'), ('the old one', 'on loud')]],
    'silver-and-gold.3': [[('pool table', '2.00'), ('trash talk', 'free'), ('balls sunk', '1'), ('it was', 'the 8')]],
    'subway-maintenance.1': [[('subway fare', '3.00'), ('stops together', '4'), ('words said', '0'), ('looked up', 'x1')]],
    'subway-maintenance.2': [[('call time', '7:00'), ('said on my way', '7:05'), ('left the house', '8:15'), ('arrived', '8:40')]],
    'suspended.1': [[('one party', '5.00'), ('names i was told', '14'), ('names i kept', '0'), ('saved as', 'blue hat')]],
    'suspended.3': [[('text me tomorrow', 'x1'), ('tomorrow', 'nothing'), ('the day after', 'nothing'), ('their story', '6 posts')]],
    'suspended.4': [[('haha', 'x6'), ('so tired', 'x2'), ('coat already on', 'x1'), ('still talking', '41 min')]],
    'talk.1': [[('quick question', 'x1'), ('minutes', '48'), ('questions asked', '0'), ('side stories', '7')]],
    'talk.2': [[('we need to talk', 'x1'), ('nothing is wrong', 'x3'), ('do what you want', 'x1'), ('exits', '0')]],
    'wont-be-the-same-again.1': [[('haircut', '45.00'), ('photos deleted', '212'), ('new sheets', '38.00'), ('looked back', 'x0')]],
    'wont-be-the-same-again.3': [[('partner in crime', 'x9'), ('holding a fish', 'x6'), ('hey', 'x14'), ('app deleted', '11:42pm')]],
}
