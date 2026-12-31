The end date now means what you want it to mean, and the prices you have today were converted so that none of them moved.

That second part matters more than it sounds. Every dated price in `data/store.json` was entered the other way round: the trade prices for WIDGET and the retail price for GADGET end on 31 March and their replacements start on 1 April. If I had only changed how the end date is read, each of those would have stopped a day early. On 31 March the trade customer would have been charged the retail 10.00 instead of their 7.00 or 6.50, because a missing contract price falls back to the retail list without a word, and GADGET would have had no price at all that day. The open trade quote Q-000001 would have been repriced at retail if it was revised on the 31st.

So the change comes in two pieces:

1. From now on an end date is the first day the price no longer applies.
2. The file format goes from version 2 to version 3. When an older file is opened, every end date in it is moved one day later, once, so 31 March becomes 1 April and each price keeps exactly the days it had. Files written by the new version are not touched again.

I checked on a copy of your file that 31 March still prices at the old figures and 1 April at the new ones, before and after a save.

Two things to know. Once the file has been written by the new version, an older copy of the program will refuse to open it. And anyone entering prices needs to be told that the convention has changed, because an end date typed the old way will now end a day short.
