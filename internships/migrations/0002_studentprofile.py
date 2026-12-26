import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def link_requests_to_profiles(apps, schema_editor):
    """Give every user who already has a request a profile, and link the request to it."""
    InternshipRequest = apps.get_model('internships', 'InternshipRequest')
    StudentProfile = apps.get_model('internships', 'StudentProfile')
    for item in InternshipRequest.objects.select_related('student'):
        user = item.student
        profile = StudentProfile.objects.filter(user=user).first()
        if profile is None:
            student_id = user.student_id
            if not student_id or StudentProfile.objects.filter(student_id=student_id).exists():
                student_id = f'USER-{user.pk}'
            # GPA was never collected before, so 0.00 marks it as "to be filled in".
            profile = StudentProfile.objects.create(
                user=user, student_id=student_id, gpa=0, major=user.faculty or 'Not set')
        item.profile = profile
        item.save(update_fields=['profile'])


class Migration(migrations.Migration):

    dependencies = [
        ('internships', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='StudentProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('student_id', models.CharField(max_length=20, unique=True)),
                ('gpa', models.DecimalField(decimal_places=2, max_digits=3)),
                ('major', models.CharField(max_length=100)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,
                                              related_name='student_profile', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['id']},
        ),
        migrations.AddField(
            model_name='internshiprequest',
            name='profile',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='internship_requests', to='internships.studentprofile'),
        ),
        migrations.RunPython(link_requests_to_profiles, migrations.RunPython.noop),
        migrations.RemoveField(model_name='internshiprequest', name='student'),
        migrations.RenameField(model_name='internshiprequest', old_name='profile', new_name='student'),
        migrations.AlterField(
            model_name='internshiprequest',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                    related_name='internship_requests', to='internships.studentprofile'),
        ),
        migrations.AlterField(
            model_name='internshiprequest',
            name='company_name',
            field=models.CharField(max_length=150),
        ),
        migrations.AlterField(
            model_name='internshiprequest',
            name='status',
            field=models.CharField(choices=[('PENDING', 'Pending Approval'), ('APPROVED', 'Approved'),
                                            ('REJECTED', 'Rejected')], default='PENDING', max_length=20),
        ),
    ]
