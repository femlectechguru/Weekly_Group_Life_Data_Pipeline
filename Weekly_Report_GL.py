


import pandas as pd
import re

from Weekly_Report_Pipeline import Ikeja_Ro_names


# Read the CSV files
df2 = pd.read_csv('Week_54_GL_Group_master_report.csv')
df1 = pd.read_csv('Week_54_main_GL_report.csv')
df3 = pd.read_csv('Agent_Code.csv')
df4 = pd.read_csv('rm_branch_region.csv')
df5 = pd.read_csv('Agents_channel.csv')
df6 = pd.read_csv('category.csv')

#Clean column names by stripping whitespace
for df in [df1, df2, df3, df4, df5]:
    df.columns = df.columns.str.strip()

# Rename columns for consistency
df2= df2.rename(columns={'@ID': 'Group'})
df6= df6.rename(columns={'S/N': 'Risk Category'})

# FIX: Clean agent code table properly
df3 = df3.rename(columns={
    'AGENT CODE': 'Agent_Code',
    'AGENT': 'AGENT_NAME'
})

# --- FIX duplicated name columns in df2 ---
df2 = df2.rename(columns={
    'Surname / Company Name': 'LAST_NAME',
    # 'FIRST_NAME': 'SECOND_NAME',
    'Surname / Company Name.1': 'SURNAME',
})


df2 = df2.drop_duplicates(subset=['Group'])
df3 = df3.drop_duplicates(subset=['Agent_Code'])
df4 = df4.drop_duplicates(subset=['RM NAME'])
df6 = df6.drop_duplicates(subset=['Risk Category'])

#merge the dataframes(Week_41_main_GL_report) on 'Group'
merged_df = df1.copy()


#Sequential merge from df2 (Group master report)
cols_to_merge = ['Master Policy Number', 'Ext Ref', 'Scheme Name', 'Agent no', 'Currency', 'Risk Category', 'members', 'Group Sum Assured', 'Relationship Manager']

for col in cols_to_merge:
    if col in df2.columns:
        merged_df = merged_df.merge(df2[['Group', col]], on='Group', how='left')
    else:
        print(f"⚠ Missing in df2: {col}")


# merged_df = pd.merge(merged_df, df6[['Risk Category', 'Select One']], left_on='Risk Category', right_on='Risk Category', how='left')

# Build RM NAME from df2 (correct source)
#There are two columns Surname / Company Name the second column should be the FIRST_NAME while the FIRST_NAME should be rename as second name
# --- Build RM NAME ---
# df2['RM NAME'] = (
#     df2['SURNAME'].astype(str).str.strip() + " " +
#     df2['FIRST_NAME.1'].astype(str).str.strip()
# )
#    
# merged_df = merged_df.merge(df2[['Group', 'RM NAME']], on='Group', how='left')

# Clean source columns first
df2['SURNAME'] = df2['SURNAME'].fillna('').str.strip()
df2['FIRST_NAME.1'] = df2['FIRST_NAME.1'].fillna('').str.strip()

# Concatenate safely
df2['RM NAME'] = (df2['SURNAME'] + ' ' + df2['FIRST_NAME.1']).str.strip()

# Replace empty strings with NaN
df2.loc[df2['RM NAME'] == '', 'RM NAME'] = pd.NA

# Merge
merged_df = merged_df.merge(df2[['Group', 'RM NAME']], on='Group', how='left')


# Merge Agent no → Agent Name
# Merge Agent number → Agent Name
# --- FIX MERGE ERROR: Ensure both are strings ---
if 'Agent no' in merged_df.columns:
    merged_df['Agent no'] = merged_df['Agent no'].astype(str).str.strip().str.replace('.0', '', regex=False)

if 'Agent_Code' in df3.columns:
    df3['Agent_Code'] = df3['Agent_Code'].astype(str).str.strip()

# Merge Agent number → Agent Name
merged_df = merged_df.merge(
    df3[['Agent_Code', 'AGENT_NAME']],
    left_on='Agent no',
    right_on='Agent_Code',
    how='left'
)

#Get month Name from Date column
merged_df['Month'] = pd.to_datetime( merged_df['Date'], errors='coerce', dayfirst=True ).dt.month_name()

# merged_df['Month'] = pd.to_datetime(
#     merged_df['Date'],
#     format='%d/%m/%Y',
#     errors='coerce'
# ).dt.month_name()


#update RM NAME and Append the New RM NAME to existing RM NAME and add Branch, Region merge
# Build New RM NAME from df2 (correct source)
new_rms = pd.DataFrame({
    'RM NAME': [
        'OYEBANJO BABATUNDE',
        'OZAH UCHECHUKWU CHUKWUKA',
        'AWODIMIBOLA FEMI'
    ],
    'BRANCH': ['IKEJA', 'WARRI','ABUJA'],
    'REGION': ['LAGOS', 'SOUTH','ABUJA']
})

df4 = pd.concat([df4, new_rms], ignore_index=True)

# Optional: remove duplicates, keep latest
df4 = df4.drop_duplicates(subset=['RM NAME'], keep='last')

#List of RM names to standardize 
# df4['RM NAME'] = df4['RM NAME'].fillna('').str.strip().str.upper()

# Rm_names = ['USANI LUCYNDA']

# df4.loc[df4['RM NAME'].isin(Rm_names), 'REGION'] = 'CORPORATE OFFICE'


#List of RM names to standardize 
Rm_names = ['USANI LUCYNDA']
# Standardize Ikeja RO names
df4.loc[df4['RM NAME'].isin(Rm_names), 'REGION'] = 'CORPORATE OFFICE'




    # Rename AGENT CODE → Agent no for broker name mapping
    # if 'AGENT CODE' in df3.columns:
    #     df3 = df3.rename(columns={'AGENT CODE': 'Agent no'})
    #     merged_df = merged_df.merge(df3[['Agent no', 'AGENT']], on='Agent no', how='left')

# Merge RM NAME → Branch, Region from rm_branch_region.csv
if 'RM NAME' in merged_df.columns:
    merged_df = merged_df.merge(df4[['RM NAME', 'BRANCH', 'REGION']], on='RM NAME', how='left')

if 'LAST_NAME' in df2.columns:
    merged_df = merged_df.merge(
        df2[['Group', 'LAST_NAME']],
        on='Group',
        how='left'
    )


# Merge Risk Category → Category Description
merged_df = merged_df.merge(df6[['Risk Category', 'Select One']], on='Risk Category', how='left')
#Create a column for Business unit IF([@[EXTERNAL_REF]]=0,"NEW BUSINESS",IF([@Next]=0,"ENDORSEMENT", "RENEWAL"))
merged_df['Business Unit'] = merged_df.apply(lambda row: 'NEW BUSINESS' if row['Ext Ref'] == 0 else ('ENDORSEMENT' if row['Next'] == 0 else 'RENEWAL'), axis=1)

print(merged_df.columns.tolist())
#reorder this columns Group,	Accepted,	Paid,	Date	,Month	,Group	,Master Policy Number,	Ext Ref	,Scheme Name,	Agent no, 	AGENT	,Currency,	BRANCH	,REGION,	Risk Category	,Select One,	members	, Group Sum Assured,	 Amount to bill ,	From Date	,Date2,	First Bill,	H.Date	,Next	,Paid	,Billing trans no,	Code,	Business Unit,	Relationship Manager	,RM NAME
desired_order = [
    '@ID','Accepted','Paid','Date','Month','Group','Master Policy Number','Ext Ref',
    'LAST_NAME','Agent no','AGENT_NAME','Currency','BRANCH','REGION',
    'Risk Category','Select One','members','Group Sum Assured','Amount to bill',
    'From Date','Date.1','First Bill','H.Date','Next','Paid','Billing trans no',
    'Code','Business Unit','Relationship Manager','RM NAME'
]

desired_order = ['@ID', 'Accepted', 'Paid', 'Date', 'Month','Group', 'Master Policy Number', 'Ext Ref', 'LAST_NAME', 'Agent no', 'AGENT_NAME', 'Currency', 'BRANCH', 'REGION', 'Risk Category', 'Select One', 'members', 'Group Sum Assured', 'Amount to bill', 'From Date', 'Date.1', 'First Bill', 'H.Date', 'Next', 'Paid', 'Billing trans no', 'Code', 'Business Unit', 'Relationship Manager', 'RM NAME']
merged_df = merged_df[desired_order]
merged_df.to_csv('Weekly_report_40_check1.csv', index=False)

# --- FIX: Add missing columns BEFORE reordering ---

# --- Add missing columns ---
for col in desired_order:
    if col not in merged_df.columns:
        merged_df[col] = ""

# Save the final merged dataframe to CSV
merged_df.to_csv('Weekly_report_GL_check53.csv', index=False)
print(df2.columns.tolist())


print("\n=== FINAL VERIFICATION SUMMARY ===")
print(f"Total rows: {len(merged_df)}")
print(f"Rows with missing BRANCH: {merged_df['BRANCH'].isna().sum()}")
print(f"Rows with missing REGION: {merged_df['REGION'].isna().sum()}")
print(f"Rows with missing AGENT_NAME: {merged_df['AGENT_NAME'].isna().sum()}")
print(f"Rows with missing Master Policy Number: {merged_df['Master Policy Number'].isna().sum()}")
print(f"Rows with missing RM NAME: {merged_df['RM NAME'].isna().sum()}")

print("\n=== SUMMARY BY BRANCH ===")
print(merged_df.groupby('BRANCH')['Amount to bill'].sum())

print("\n=== SUMMARY BY REGION ===")
print(merged_df.groupby('REGION')['Amount to bill'].sum())

print("\n=== SUMMARY BY AGENT ===")
print(merged_df.groupby('AGENT_NAME')['Amount to bill'].sum())

print("\n=== SUMMARY BY POLICY ===")
print(merged_df.groupby('Master Policy Number')['Amount to bill'].sum())

print("\n=== SUMMARY BY RM NAME ===")
print(merged_df.groupby('RM NAME')['Amount to bill'].sum())
print(df2.columns.tolist())
# df2 = df2.rename(columns={
#     'LAST_NAME': 'SURNAME',
#     'SECOND_NAME': 'FIRST_NAME_MAIN',
#     'OTHER_FORENAMES': 'OTHER_NAMES_MAIN',

#     # Rename the second set of first names
#     'FIRST_NAME.1': 'FIRST_NAME_MEMBER',
#     'OTHER_FORENAMES.1': 'OTHER_NAMES_MEMBER'
# })

# # Also am concat the names for this RM NAME Col
# df2['RM NAME'] = (
#     df2['FIRST_NAME'].astype(str).str.strip() + " " +
#     df2['SECOND_NAME'].astype(str).str.strip()
# )
