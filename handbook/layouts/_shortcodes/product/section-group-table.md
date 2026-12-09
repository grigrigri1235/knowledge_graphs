{{- /* To edit the content, see: https://gitlab.com/gitlab-com/www-gitlab-com/-/blob/master/data/stages.yml */}}
{{- /*Initialize.*/}}
{{- $section_group := "" }}

{{- /*Get params.*/}}
{{- with (.Get 0) }}
  {{- $section_group = . }}
{{- else }}
  {{- errorf "The %q shortcode requires a single positional argument for section_group."}}
{{- end }}

{{- $foundMemberDict := dict }}
{{- $engTeamDict := dict }}
{{- $uxTeamDict := dict }}
{{- $pmTeamDict := dict }}
{{- $emTeamDict := dict }}

{{- range hugo.Data.public.stages.stages }}
  {{- range .groups }}
    {{- if eq .name $section_group }}
      {{- /* `pm`, `ux` and `em` each hold either a single name or a list of names. */}}
      {{- $pmNames := slice }}
      {{- with .pm }}
        {{- range (cond (reflect.IsSlice .) . (slice .)) }}
          {{- $pmNames = $pmNames | append (lower .) }}
        {{- end }}
      {{- end }}

      {{- $uxNames := slice }}
      {{- with .ux }}
        {{- range (cond (reflect.IsSlice .) . (slice .)) }}
          {{- $uxNames = $uxNames | append (lower .) }}
        {{- end }}
      {{- end }}

      {{- /* `em` is the current field. `backend_engineering_manager` is the legacy name still used by a few groups. */}}
      {{- $emNames := slice }}
      {{- with (or .em .backend_engineering_manager) }}
        {{- range (cond (reflect.IsSlice .) . (slice .)) }}
          {{- $emNames = $emNames | append (lower .) }}
        {{- end }}
      {{- end }}

      {{- /* Engineering ICs carry the group's `eng_ic_team_tag` in `team_tags` or `departments`. */}}
      {{- with .eng_ic_team_tag }}
        {{- $tag := slice . }}
        {{- $tagMembers := where hugo.Data.public.team "team_tags" "intersect" $tag }}
        {{- $departmentMembers := where hugo.Data.public.team "departments" "intersect" $tag }}
        {{- range ($tagMembers | append $departmentMembers | uniq) }}
          {{- if not (in $emNames (lower .name)) }}
            {{- $engTeamDict = merge $engTeamDict (dict (lower .gitlab) . ) }}
            {{- $foundMemberDict = merge $foundMemberDict (dict (lower .gitlab) . ) }}
          {{- end }}
        {{- end }}
      {{- end }}

      {{- range hugo.Data.public.team }}
        {{- if in $pmNames (lower .name) }}
          {{- $pmTeamDict = merge $pmTeamDict (dict (lower .gitlab) . ) }}
          {{- $foundMemberDict = merge $foundMemberDict (dict (lower .gitlab) . ) }}
        {{- end }}
        {{- if in $emNames (lower .name) }}
          {{- $emTeamDict = merge $emTeamDict (dict (lower .gitlab) . ) }}
          {{- $foundMemberDict = merge $foundMemberDict (dict (lower .gitlab) . ) }}
        {{- end }}
        {{- if in $uxNames (lower .name) }}
          {{- $uxTeamDict = merge $uxTeamDict (dict (lower .gitlab) . ) }}
          {{- $foundMemberDict = merge $foundMemberDict (dict (lower .gitlab) . ) }}
        {{- end }}
      {{- end }}
    {{- end }}
  {{- end }}
{{- end }}

#### {{ $section_group }}

<table>
  <thead>
    <tr>
      <th>Type</th>
      <th>Names</th>
      <th>Count</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Product Manager</th>
      <td>{{- range $pmTeamDict }}
            {{ partial "member/with-gitlab-link" . }}
          {{- end }}</td>
      <td>{{- len $pmTeamDict }}</td>
    </tr>
    <tr>
      <th>Product Design</th>
      <td>{{- range $uxTeamDict }}
            {{ partial "member/with-gitlab-link" . }}
          {{- end }}</td>
      <td>{{- len $uxTeamDict }}</td>
    </tr>
    <tr>
      <th>Engineering Manager</th>
      <td>{{- range $emTeamDict }}
            {{ partial "member/with-gitlab-link" . }}
          {{- end }}</td>
      <td>{{- len $emTeamDict }}</td>
    </tr>
    <tr>
      <th>Engineering</th>
      <td>{{- range $engTeamDict }}
            {{ partial "member/with-gitlab-link" . }}
          {{- end }}</td>
      <td>{{- len $engTeamDict }}</td>
    </tr>
    <tr>
      <th>Total</th>
      <td></td>
      <td>{{- len $foundMemberDict }}</td>
    </tr>
  </tbody>
</table>
