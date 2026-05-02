# Result Parameter Details


## Peripheral Control Status

The SMPC outputs the peripheral control status to the status register (SR) when the
SMPC control mode is used. The status register (SR) is a register that can be read
without regard for the INTBACK command. However, when the register is read
when the INTBACK command is not in use, all bits except the RESB bit will be
undefined.


<table>
<tr>
<th></th>
<th colspan="5">bit7</th>
<th></th>
<th colspan="2">bit0</th>
</tr>
<tr>
<th>SR</th>
<th>1</th>
<th>PDL</th>
<th>NPE</th>
<th>RESB</th>
<th>P2MD1</th>
<th>P2MD0</th>
<th>P1MD1</th>
<th>P1MD0</th>
</tr>
<tr>
<td></td>
<td>P1MD:</td>
<td colspan="7">Port 1 Mode</td>
</tr>
<tr>
<td rowspan="2"></td>
<td></td>
<td colspan="7" rowspan="2">00: 15-byte mode (Returns peripheral data up to a maximum of 15 bytes.) 01: 255-byte mode (Returns peripheral data up to a maximum of 255 bytes.) 10: Unused</td>
</tr>
<tr>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td colspan="7">11: 0-byte mode (Port is not accessed.)</td>
</tr>
<tr>
<td></td>
<td>P2MD:</td>
<td colspan="7">Port 2 Mode</td>
</tr>
<tr>
<td rowspan="3"></td>
<td></td>
<td colspan="7" rowspan="3">00: 15-byte mode (Returns peripheral data up to a maximum of 15 bytes.) 01: 255-byte mode (Returns peripheral data up to a maximum of 255 bytes.) 10: Unused</td>
</tr>
<tr>
<td></td>
</tr>
<tr>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td colspan="6">11: 0-byte mode (Port is not accessed.)</td>
<td></td>
</tr>
<tr>
<td></td>
<td>RESB:</td>
<td colspan="5">Reset Button Status Bit</td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td>0:</td>
<td colspan="3">Reset Button OFF</td>
<td></td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td>1:</td>
<td colspan="4">Reset Button ON</td>
<td colspan="2"></td>
</tr>
<tr>
<td></td>
<td></td>
<td></td>
<td colspan="6">Reading without regard for INTBACK command is possible. (Shows status for each V-BLANK-IN.)</td>
</tr>
<tr>
<td rowspan="2"></td>
<td>NPE:</td>
<td colspan="5" rowspan="2">Remaining Peripheral Existence Bit 0: No remaining data</td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td>1:</td>
<td colspan="3">Remaining data</td>
<td></td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td>PDL:</td>
<td colspan="4">Peripheral Data Location Bit</td>
<td></td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td colspan="5">0: 2nd or above peripheral data</td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td></td>
<td colspan="5">1: 1st peripheral data</td>
<td></td>
<td></td>
</tr>
<tr>
<td></td>
<td>bit7:</td>
<td colspan="4">Always 1</td>
<td></td>
<td></td>
<td></td>
</tr>
</table>


SEG

Figure 3.13 Peripheral Control Status

<!-- PageNumber="66" -->
