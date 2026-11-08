# Algorithm references and retained notices

## BioVoxxel limited mean

`src/molim.py` and `src/dilim.py` follow the histogram decision rules in Jan Brocher's
`Limited_Mean.java`, accessed 2026-11-08:
https://github.com/biovoxxel/BioVoxxel-Toolbox/blob/master/Biovoxxel_Plugins/src/main/java/de/biovoxxel/toolbox/Limited_Mean.java

Reference: J. Brocher, “Qualitative and Quantitative Evaluation of Two New
Histogram Limiting Binarization Algorithms,” Int. J. Image Process. 8(2),
2014, pp. 30–48.

The source contains both of the following notices, retained here. No claim
of an exclusive license for the upstream source is made. Project changes
include original-intensity threshold reporting, explicit foreground choice,
empty-partition errors and constant-image handling. The plugin's incidental
mutable median state between calls is not reproduced.

```text
Copyright (C), Jan Brocher / BioVoxxel. All rights reserved.

All Macros/Plugins were written by Jan Brocher/BioVoxxel.

Redistribution and use in source and binary forms of all plugins and macros,
with or without modification, are permitted provided that the following
conditions are met:

1.) Redistributions of source code must retain the above copyright notice,
this list of conditions and the following disclaimer.
2.) Redistributions in binary form must reproduce the above copyright notice,
this list of conditions and the following disclaimer in the documentation
and/or other materials provided with the distribution.
3.) Neither the name of BioVoxxel nor the names of its contributors may be
used to endorse or promote products derived from this software without
specific prior written permission.

DISCLAIMER:

THIS SOFTWARE IS PROVIDED BY THE REGENTS AND CONTRIBUTORS “AS IS” AND ANY
EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE REGENTS OR CONTRIBUTORS BE LIABLE FOR ANY
DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND
ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF
THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

Copyright (C), 2014, Jan Brocher / BioVoxxel

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.

IN NO EVENT WILL ANY COPYRIGHT HOLDER, OR ANY OTHER PARTY WHO MODIFIES
AND/OR CONVEYS THE PROGRAM AS PERMITTED ABOVE, BE LIABLE TO YOU FOR DAMAGES,
INCLUDING ANY GENERAL, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES ARISING
OUT OF THE USE OR INABILITY TO USE THE PROGRAM (INCLUDING BUT NOT LIMITED TO
LOSS OF DATA OR DATA BEING RENDERED INACCURATE OR LOSSES SUSTAINED BY YOU OR
THIRD PARTIES OR A FAILURE OF THE PROGRAM TO OPERATE WITH ANY OTHER PROGRAMS),
EVEN IF SUCH HOLDER OR OTHER PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF
SUCH DAMAGES.

Please cite:
Qualitative and Quantitative Evaluation of Two New Histogram Limiting
Binarization Algorithms
J. Brocher, Int. J. Image Process. 8(2), 2014 pp. 30-48
```

GPL version 3 text: https://www.gnu.org/licenses/gpl-3.0.txt

## Triangle

Independent histogram-geometry implementation, compared with the endpoint,
tail-orientation and shift conventions described in ImageJ AutoThresholder:
https://github.com/imagej/ImageJ/blob/master/ij/process/AutoThresholder.java

Original method: Zack, Rogers and Latt, “Automatic Measurement of Sister
Chromatid Exchange Frequency,” J. Histochem. Cytochem. 25(7), 1977, 741–753.
ImageJ describes modifications by Johannes Schindelin and Gabriel Landini.
