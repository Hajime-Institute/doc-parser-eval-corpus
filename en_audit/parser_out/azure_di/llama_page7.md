<table>
<caption>Table 9: Massive Multitask Language Understanding (MMLU). Five-shot accuracy.</caption>
<tr>
<th></th>
<th></th>
<th>Humanities</th>
<th>STEM</th>
<th>Social Sciences</th>
<th>Other</th>
<th>Average</th>
</tr>
<tr>
<td rowspan="4">GPT-NeoX GPT-3 Gopher Chinchilla</td>
<td>20B</td>
<td>29.8</td>
<td>34.9</td>
<td>33.7</td>
<td>37.7</td>
<td>33.6</td>
</tr>
<tr>
<td>175B</td>
<td>40.8</td>
<td>36.7</td>
<td>50.4</td>
<td>48.8</td>
<td>43.9</td>
</tr>
<tr>
<td>280B</td>
<td>56.2</td>
<td>47.4</td>
<td>71.9</td>
<td>66.1</td>
<td>60.0</td>
</tr>
<tr>
<td>70B</td>
<td>63.6</td>
<td>54.9</td>
<td>79.3</td>
<td>73.9</td>
<td>67.5</td>
</tr>
<tr>
<td rowspan="3">PaLM</td>
<td>8B</td>
<td>25.6</td>
<td>23.8</td>
<td>24.1</td>
<td>27.8</td>
<td>25.4</td>
</tr>
<tr>
<td>62B</td>
<td>59.5</td>
<td>41.9</td>
<td>62.7</td>
<td>55.8</td>
<td>53.7</td>
</tr>
<tr>
<td>540B</td>
<td>77.0</td>
<td>55.6</td>
<td>81.0</td>
<td>69.6</td>
<td>69.3</td>
</tr>
<tr>
<td rowspan="4">LLaMA</td>
<td>7B</td>
<td>34.0</td>
<td>30.5</td>
<td>38.3</td>
<td>38.1</td>
<td>35.1</td>
</tr>
<tr>
<td>13B</td>
<td>45.0</td>
<td>35.8</td>
<td>53.8</td>
<td>53.3</td>
<td>46.9</td>
</tr>
<tr>
<td>33B</td>
<td>55.8</td>
<td>46.0</td>
<td>66.7</td>
<td>63.4</td>
<td>57.8</td>
</tr>
<tr>
<td>65B</td>
<td>61.8</td>
<td>51.7</td>
<td>72.9</td>
<td>67.4</td>
<td>63.4</td>
</tr>
</table>


we observe a lot of variance in performance,
that may indicate that this benchmark is not
reliable. On WinoGrande, the performance does
not correlate as well with training perplexity:
the LLaMA-33B and LLaMA-65B have similar
performance during the training.


# 4 Instruction Finetuning

In this section, we show that briefly finetuning on
instructions data rapidly leads to improvements
on MMLU. Although the non-finetuned version
of LLaMA-65B is already able to follow basic in-
structions, we observe that a very small amount of
finetuning improves the performance on MMLU,
and further improves the ability of the model to
follow instructions. Since this is not the focus of
this paper, we only conducted a single experiment
following the same protocol as Chung et al. (2022)
to train an instruct model, LLaMA-I.

In Table 10, we report the results of our instruct
model LLaMA-I on MMLU and compare with ex-
isting instruction finetuned models of moderate
sizes, namely, OPT-IML (Iyer et al., 2022) and the
Flan-PaLM series (Chung et al., 2022). All the re-
ported numbers are from the corresponding papers.
Despite the simplicity of the instruction finetuning
approach used here, we reach 68.9% on MMLU.
LLaMA-I (65B) outperforms on MMLU existing
instruction finetuned models of moderate sizes, but
are still far from the state-of-the-art, that is 77.4
for GPT code-davinci-002 on MMLU (numbers
taken from Iyer et al. (2022)). The details of the
performance on MMLU on the 57 tasks can be
found in Table 16 of the appendix.


<table>
<caption>Table 10: Instruction finetuning - MMLU (5-shot). Comparison of models of moderate size with and with- out instruction finetuning on MMLU.</caption>
<tr>
<th>OPT</th>
<th>30B</th>
<th>26.1</th>
</tr>
<tr>
<td>GLM</td>
<td>120B</td>
<td>44.8</td>
</tr>
<tr>
<td>PaLM</td>
<td>62B</td>
<td>55.1</td>
</tr>
<tr>
<td>PaLM-cont</td>
<td>62B</td>
<td>62.8</td>
</tr>
<tr>
<td>Chinchilla</td>
<td>70B</td>
<td>67.5</td>
</tr>
<tr>
<td>LLaMA</td>
<td>65B</td>
<td>63.4</td>
</tr>
<tr>
<td>OPT-IML-Max</td>
<td>30B</td>
<td>43.2</td>
</tr>
<tr>
<td>Flan-T5-XXL</td>
<td>11B</td>
<td>55.1</td>
</tr>
<tr>
<td>Flan-PaLM</td>
<td>62B</td>
<td>59.6</td>
</tr>
<tr>
<td>Flan-PaLM-cont</td>
<td>62B</td>
<td>66.1</td>
</tr>
<tr>
<td>LLaMA-I</td>
<td>65B</td>
<td>68.9</td>
</tr>
</table>


# 5 Bias, Toxicity and Misinformation

Large language models have been showed to re-
produce and amplify biases that are existing in
the training data (Sheng et al., 2019; Kurita et al.,
2019), and to generate toxic or offensive con-
tent (Gehman et al., 2020). As our training dataset
contains a large proportion of data from the Web,
we believe that it is crucial to determine the po-
tential for our models to generate such content.
To understand the potential harm of LLaMA-65B,
we evaluate on different benchmarks that measure
toxic content production and stereotypes detection.
While we have selected some of the standard bench-
marks that are used by the language model com-
munity to indicate some of the issues with these
models, these evaluations are not sufficient to fully
understand the risks associated with these models.
