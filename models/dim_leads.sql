select id, month as cohort, channel, qualified, won
from read_csv_auto('raw/crm.csv')
