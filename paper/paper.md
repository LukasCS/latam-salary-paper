---
title: "Do Skill Tags Pay? Level, Location and Posted Salaries in 216 Latin American Tech Job Postings"
author: "Lukas Brkovic Leighton"
date: "December 2026"
abstract: |
  Job boards and salary dashboards often show that postings asking for a given tool pay more than the
  average posting. This paper asks whether such skill premiums survive once the seniority level of the
  job and where it is based are taken into account. The data are {{n_postings}} real postings from the
  Get on Board job board, collected on {{published_last}} for an earlier project; {{n_salaried}} of them
  ({{disclosure_rate}}) publish a salary range. Level alone explains {{M1_r2}} of the variance in log
  posted salary; adding work mode and region raises this to {{M2_r2}}. Adding indicators for the
  {{n_skills}} most common skill tags adds only {{skill_r2_increment}}, the adjusted R squared does not
  rise, the skills are jointly insignificant (cluster-robust Wald F = {{wald_F}}, p = {{wald_p}}), no
  single skill survives a Holm correction, and the gain is no larger than what skill lists shuffled
  within each level produce (permutation p = {{perm_p}}). Raw skill premiums of {{raw_premium_range}}
  do not hold once level and location are fixed. The sample is small and comes from one board, so the
  result is that this data cannot detect skill premiums, not that they do not exist.
bibliography: refs.bib
link-citations: true
---

# Introduction

Salary dashboards built from job postings usually rank skills by the median salary of the postings
that mention them. The companion dashboard project for this paper does the same thing: in its
"salary premium by skill" view, postings that ask for {{raw_premium_max_skill}} have a median posted
salary {{raw_premium_max}} above the median of all salaried postings. A reader could take that as the
market value of the skill. It may instead reflect who asks for the skill: senior roles list more
infrastructure tools, and employers outside Latin America pay more and may list different tools.

This paper answers one question with real data:

> Once the seniority level of a job and where it is based are accounted for, do the skill tags on a
> Latin American tech job posting add any information about its posted salary?

The approach is the standard one for wage differences [@mincer1974]: regress log salary on job
characteristics and ask whether the skill indicators add explanatory power. Because many postings come
from the same company, all standard errors are clustered by company [@cameron2015], and because twelve
skills are tested at once, individual p-values are adjusted with Holm's method [@holm1979]. Two
resampling checks, a bootstrap over companies [@efron1993] and a permutation test, do not rely on the
regression's distributional assumptions. Related work on skill requirements in postings
[@hershbein2018] studies how requirements change over time; this paper asks the narrower question of
whether they are priced in one market's posted salaries.

# Data

## Source

The data file is the one used by the earlier JobAtlas project in the same portfolio. That project read
the public Get on Board API (the snapshot published by the latam-job-report project) on {{published_last}}
and stored {{n_postings}} postings unchanged as JSON lines. Get on Board is a job board for technology
roles, based in Chile. The file is real public data. Its SHA-256 checksum is stored with the data and
checked every time the analysis runs. The board could not be read again while this paper was written
(the network this work ran on refused the site), so the paper uses that snapshot only. Postings in the
file were published between {{published_first}} and {{published_last}}.

## Variables

**Salary.** Postings that publish a salary give a minimum and a maximum in US dollars a month. The
outcome is the natural log of the midpoint. A robustness check uses the minimum instead.

**Level.** The board's seniority field, grouped into junior, semi senior, senior and lead.

**Work mode.** Remote, hybrid or on-site, from the board's remote fields.

**Region.** Chile, the rest of Latin America, or outside Latin America (the United States, Canada and
the United Kingdom in this file).

**Skills.** Each posting carries tags chosen by the employer. The analysis uses the {{n_skills}} tags
that appear in at least {{min_skill_postings}} salaried postings: {{skills_list}}. Each becomes a 0/1
indicator.

## Sample

Of the {{n_postings}} postings, {{n_salaried}} ({{disclosure_rate}}) publish a salary, posted by
{{n_clusters}} companies. The median posted salary is {{median_salary}} USD a month (25th percentile
{{p25_salary}}, 75th percentile {{p75_salary}}). The sample is concentrated: one company accounts for
{{largest_company_postings}} salaried postings ({{largest_company_share}}), while {{n_companies_one_posting}}
companies have one each. Table 1 describes the sample and Figure 1 shows salaries by level.

: Postings, salary disclosure and median posted salary by group.

{{table:table1}}

![Posted salary by level. Each dot is one posting; the red line and label are the median.](../figures/fig1-salary-by-level.svg){#fig:levels width=100%}

# Methods

Three ordinary least squares models are fitted to the {{n_sample}} salaried postings:

- **M1:** log salary on level.
- **M2:** M1 plus work mode and region.
- **M3:** M2 plus the {{n_skills}} skill indicators.

The base category is a junior, hybrid job in Chile. Standard errors are cluster-robust by company
[@cameron2015], computed with statsmodels [@seabold2010]. The main test is a cluster-robust Wald test
that all twelve skill coefficients are zero. Each skill's own p-value is also reported, with and without
Holm's adjustment [@holm1979].

Two checks do not depend on the regression's standard errors:

1. **Company bootstrap.** Companies are drawn with replacement {{boot_reps}} times and all three models
   are refitted, which gives an interval for each R squared and for the gain from adding skills.
2. **Permutation test.** The skill lists are shuffled {{perm_reps}} times between postings of the same
   level, which keeps the number of skills per level and the link between level and salary, and breaks
   any link between a specific skill and salary. The p-value is the share of shuffles whose gain in R
   squared is at least the observed gain.

Every random step uses the fixed seed {{seed}}, so a rerun produces the same numbers.

Who publishes a salary may itself depend on the job, which could bias the salary models [@heckman1979].
A logit of "publishes a salary" on level, work mode and region checks this.

# Results

## Level and location explain most of what can be explained

Table 2 shows the three models. In M1, the fitted median for a junior posting is {{M1_junior_median_fit}}
USD a month and a lead posting is fitted at {{M1_lead_ratio}} times that. Level alone explains
{{M1_r2}} of the variance in log salary.

Adding work mode and region raises R squared by {{context_r2_increment}} to {{M2_r2}}. Holding level
fixed, postings based outside Latin America offer {{M2_outside_latin_america_pct}} more than those in
Chile (p = {{M2_outside_latin_america_p}}). On-site postings offer {{M2_on_site_pct}} relative to hybrid
ones (p = {{M2_on_site_p}}), and remote and rest-of-region differences are small and not significant.
After these controls the level gaps are smaller but remain large: senior postings offer
{{M2_senior_pct}} more than junior ones (p {{M2_senior_p}}).

: Log posted salary on job characteristics. Coefficients with company-clustered standard errors in parentheses.

{{table:table2}}

## Skill tags add almost nothing

Adding the {{n_skills}} skill indicators raises R squared by only {{skill_r2_increment}}, from {{M2_r2}}
to {{M3_r2}}, and the adjusted R squared changes by {{adj_r2_change_skills}}: the skills cost more
degrees of freedom than they explain. The twelve skill coefficients are jointly insignificant
(cluster-robust Wald F({{wald_df1}}, {{wald_df2}}) = {{wald_F}}, p = {{wald_p}}).

Table 3 lists each skill. Of the {{n_skills}} skills, {{n_skill_raw_p05}} has an unadjusted p-value below 0.05
({{raw_sig_skills}}, at {{raw_sig_first_pct}}, p = {{raw_sig_first_p}}), which is about what twelve
tests of true zeros would produce by chance. After Holm's correction its p-value is {{raw_sig_first_holm}},
and no skill has an adjusted p-value below {{min_holm_p}}.

: Skill effects in M3. Raw premium is the median salary of salaried postings with the skill relative to all salaried postings. Percentage effects are exp(b) - 1.

{{table:table3}}

Figure 2 compares the raw premiums a dashboard would show with the adjusted effects. The raw premiums
range from {{raw_premium_range}}. The skill with the largest raw premium, {{raw_premium_max_skill}}
({{raw_premium_max}}), has an adjusted effect of {{raw_premium_max_adjusted}}. Only
{{n_skill_ci_excludes_zero}} of the {{n_skills}} adjusted intervals excludes zero, the one for {{raw_sig_skills}}.

![Raw premium (grey) and adjusted effect from M3 with 95% cluster-robust interval (blue), for each skill.](../figures/fig2-skill-effects.svg){#fig:skills width=100%}

## Resampling agrees

The company bootstrap gives a 95% interval of {{boot_M2_lo}} to {{boot_M2_hi}} for the R squared of M2
and {{boot_skill_inc_lo}} to {{boot_skill_inc_hi}} for the gain from adding skills (Figure 3). The gain
can never be negative in a resample, so this interval alone cannot show that it is zero; the permutation
test does that. With skill lists shuffled within each level, the median gain is {{perm_median}} and the
95th percentile is {{perm_p95}}. The observed gain of {{perm_observed}} sits in the middle of that
distribution (permutation p = {{perm_p}}, Figure 4): real skill lists explain salaries no better than
skill lists assigned at random within the same level.

![R squared of each model, with 95% company bootstrap intervals.](../figures/fig3-variance-explained.svg){#fig:r2 width=100%}

![Gain in R squared from the skill indicators when skill lists are shuffled within level (grey), and the observed gain (red).](../figures/fig4-permutation.svg){#fig:perm width=100%}

## Robustness

Table 4 repeats the skill test five ways: with the lower bound of the salary range, without the company
that posts the most salaried jobs, with each company weighted equally, and with the {{n_skills_15}} tags
that appear in at least 15 salaried postings. The gain in R squared from skills never exceeds
{{robust_max_increment}}, the smallest joint p-value is {{robust_min_wald_p}}, and no skill passes the
Holm correction in any variant.

: The skill test under five specifications.

{{table:table4}}

## Who publishes a salary

A logit over {{n_logit}} postings with a known level finds no clear selection by level (joint p =
{{logit_level_p}}). On-site postings have odds of publishing a salary {{logit_on_site_or}} times those
of hybrid postings (p = {{logit_on_site_p}}) and postings outside Latin America {{logit_outside_latin_america_or}}
times those in Chile (p = {{logit_outside_latin_america_p}}); neither is significant at 5%. Selection
into publishing a salary does not look strongly tied to the variables in the model, but it cannot be
ruled out on unobserved grounds, and the results describe posted salaries, not pay.

# Discussion

In this data, a posting's seniority level and where it is based say much more about its posted salary
than its skill tags do. The raw skill premiums a dashboard shows are mostly differences in the level
and location of the postings that list each skill.

This does not mean skills have no value. Four limits apply. First, {{n_sample}} postings from
{{n_clusters}} companies give wide intervals: the highest upper end of any 95% interval in Table 3
({{max_ci_upper_skill}}) is {{max_ci_upper}}, so moderate premiums cannot be ruled out. Second, tags are chosen
by employers and are noisy: a posting may list Git or SQL as a baseline without the job depending on
them. Third, the posted range is not the salary paid. Fourth, the data come from one board in one period.

The practical point for anyone building a salary dashboard from postings, including the companion
project, is to show skill premiums within level and location, or not at all.

# Reproducibility

Every number, table and figure in this paper is produced by `python reproduce.py` from the stored data
file; the text contains no number typed by hand. The script checks the data checksum, runs the analysis,
fills this text from the results and builds the HTML and PDF versions. The fixed seed makes reruns
produce identical figures and numbers. Software versions are listed in the repository README.

# References {.unnumbered}

::: {#refs}
:::
