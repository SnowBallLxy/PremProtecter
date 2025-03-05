# 问题
1. 部分项目在网页上能显示对应 revision 的代码，但是 svn 无法定位到
```
svn export -r 2977422 https://plugins.svn.wordpress.org/lastudio-element-kit/trunk/ ./lastudio-element-kit_2977422
svn: E195012: Unable to find repository location for 'https://plugins.svn.wordpress.org/lastudio-element-kit/trunk' in revision 2977422
```
网页：https://plugins.trac.wordpress.org/browser/lastudio-element-kit?rev=2977422#trunk